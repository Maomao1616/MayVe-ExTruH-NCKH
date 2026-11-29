// bi_mat.example.h -- MAU. Chep thanh bi_mat.h (cung thu muc) roi dien so that.
// bi_mat.h KHONG len Git (.gitignore). Khong dan noi dung bi_mat.h vao tai lieu, anh chup, tin nhan.
#pragma once

// Wi-Fi ma ESP noi vao (vd diem phat tu dien thoai). Chi ho tro 2,4 GHz.
#define WIFI_SSID     "ten-wifi"
#define WIFI_PASS     "mat-khau-wifi"
// Them mang du phong (tuy chon, toi da 3). ESP quet va chon mang nao SONG MANH NHAT trong danh sach.
// Muon dung thi bo `//` o dau dong.
// #define WIFI_SSID2    "wifi-nha"
// #define WIFI_PASS2    "mat-khau-2"
// #define WIFI_SSID3    "wifi-khac"
// #define WIFI_PASS3    "mat-khau-3"

// Ten mien may chu (khong co https://, khong co / o cuoi). ESP goi wss://SERVER_HOST/api/device/ws
#define SERVER_HOST   "plotter.tenmien.com"
#define SERVER_PORT   443

// Chia khoa thiet bi: dung chuoi trong data\esp_key.txt cua may chu (>= 16 ky tu). esp\build.ps1 -NewKey tao ca hai.
#define DEVICE_KEY    "dan-chia-khoa-o-day"

// Ten thiet bi hien o Cai dat (khong bi mat).
#define DEVICE_ID     "esp32s3-mayve"
