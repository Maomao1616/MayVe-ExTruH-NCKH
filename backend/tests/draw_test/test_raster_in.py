import io

import numpy as np
import pytest
from PIL import Image

from app.services.drawing import DrawError, raster_in, spec, tone


def png(w, h, fill=128, mode="L", fmt="PNG"):
    im = Image.new(mode, (w, h), fill)
    b = io.BytesIO()
    im.save(b, fmt)
    return b.getvalue()


def rp(**kw):
    kw.setdefault("pen_width_mm", 0.4)            # số chuẩn bên dưới tính với bút 0,4 (mặc định cũ)
    return spec.parse("raster", kw)


def test_small_image_is_upscaled_only_to_what_the_frame_needs():
    r = raster_in.load(png(300, 200), rp(), 120, 277)
    assert max(r.gray.shape) == 600                       # 120 mm / 0,4 × 2,0: đủ cho khung, không hơn
    assert r.width_mm == pytest.approx(120) and r.height_mm == pytest.approx(80)


def test_upscale_is_capped_at_720px():
    r = raster_in.load(png(100, 100), rp(pen_width_mm=0.2), 285, 318)
    assert max(r.gray.shape) == raster_in.UPSCALE_TO_PX


def test_small_frame_uses_the_minimum_working_side():
    r = raster_in.load(png(300, 200), rp(), 40, 40)       # khung nhỏ: chạm sàn MIN_SIDE_PX
    assert max(r.gray.shape) == 400                        # sàn MIN_SIDE_PX


def test_downscale_to_pen_resolution():
    r = raster_in.load(png(6000, 4000), rp(pen_width_mm=0.4), 200, 287)
    assert max(r.gray.shape) == round(200 / 0.4 * 2.0)  # 1000 -> chạm sàn 400 nên là 1000
    r2 = raster_in.load(png(6000, 4000), rp(pen_width_mm=0.2), 200, 287)
    assert max(r2.gray.shape) > max(r.gray.shape)


def test_draft_is_smaller_than_final():
    d = raster_in.load(png(6000, 4000), rp(quality="draft"), 285, 318)
    f = raster_in.load(png(6000, 4000), rp(quality="final"), 285, 318)
    assert max(d.gray.shape) < max(f.gray.shape)


def test_crop_changes_aspect_and_size():
    r = raster_in.load(png(1000, 1000), rp(crop_w=0.5, crop_h=1.0), 200, 200)
    assert r.gray.shape[1] * 2 == pytest.approx(r.gray.shape[0], abs=2)
    assert r.width_mm == pytest.approx(100) and r.height_mm == pytest.approx(200)


def test_transparent_becomes_white():
    im = Image.new("RGBA", (50, 50), (0, 0, 0, 0))
    b = io.BytesIO(); im.save(b, "PNG")
    r = raster_in.load(b.getvalue(), rp(), 100, 100)
    assert r.gray.min() == 255


def test_bad_data_is_draw_error():
    with pytest.raises(DrawError) as e:
        raster_in.load(b"not an image", rp(), 100, 100)
    assert e.value.code == "bad_image"


def test_exif_rotation_swaps_axes():
    im = Image.new("L", (400, 200), 200)
    exif = Image.Exif(); exif[0x0112] = 6
    b = io.BytesIO(); im.save(b, "JPEG", exif=exif)
    r = raster_in.load(b.getvalue(), rp(), 100, 100)
    assert r.gray.shape[0] > r.gray.shape[1]


def test_tone_levels_and_invert():
    g = np.array([[0, 128, 255]], dtype=np.uint8)
    d = tone.darkness(g, rp(), spec.parse("style", {}))
    assert d[0, 0] == pytest.approx(1.0) and d[0, 2] == pytest.approx(0.0)
    d2 = tone.darkness(g, rp(), spec.parse("style", {"invert": True}))
    assert d2[0, 0] == pytest.approx(0.0)
    d3 = tone.darkness(g, rp(black_point=100, white_point=200), spec.parse("style", {}))
    assert d3[0, 0] == pytest.approx(1.0) and d3[0, 2] == pytest.approx(0.0)


def test_auto_levels_stretches_a_dull_photo():
    g = np.tile(np.linspace(100, 160, 200, dtype=np.uint8), (50, 1))       # chỉ dùng 60/255 mức xám
    on = tone.darkness(g, rp(), spec.parse("style", {}))
    off = tone.darkness(g, rp(auto_levels=False), spec.parse("style", {}))
    assert on.max() - on.min() > 0.9 and off.max() - off.min() < 0.3


def test_auto_levels_leaves_flat_images_alone():
    g = np.full((20, 20), 128, dtype=np.uint8)
    d = tone.darkness(g, rp(), spec.parse("style", {}))
    assert np.ptp(d) == 0


def test_reference_box_uses_the_real_frame_when_given():
    from app.services.drawing import raster
    assert raster.reference_box({"paper": "a4", "margin_mm": 5}) == (200.0, 287.0)
    assert raster.reference_box({"paper": "a4", "margin_mm": 5, "width_mm": 80, "height_mm": 60}) == (80.0, 60.0)


def test_image_already_at_working_size_is_not_resampled_again():
    # ảnh đã thu nhỏ ở trình duyệt, lệch tối đa 1 điểm vì làm tròn: giữ nguyên điểm ảnh
    r = raster_in.load(png(1000, 1332), rp(), 200, 287)
    assert r.gray.shape == (1332, 1000)


def test_sharpen_is_off_by_default_and_makes_an_edge_steeper_without_moving_flat_areas():
    g = np.full((60, 120), 200, np.uint8)
    g[:, 60:] = 100                                                        # một ranh sáng / tối thẳng đứng
    base = tone.darkness(g, rp(auto_levels=False), spec.parse("style", {}))
    same = tone.darkness(g, rp(auto_levels=False, sharpen=0.0), spec.parse("style", {}), None, 0.4)
    assert np.array_equal(base, same)                                      # mặc định = như trước, số chuẩn không đổi
    sharp = tone.darkness(g, rp(auto_levels=False, sharpen=1.5), spec.parse("style", {}), None, 0.4)
    assert sharp[30, 5] == pytest.approx(base[30, 5], abs=1e-3) and sharp[30, 115] == pytest.approx(base[30, 115], abs=1e-3)   # chỗ phẳng giữ nguyên
    assert sharp[30, 63] > base[30, 63] and sharp[30, 56] < base[30, 56]   # hai bên ranh: tối thêm tối, sáng thêm sáng
    with pytest.raises(DrawError):
        rp(sharpen=9)
