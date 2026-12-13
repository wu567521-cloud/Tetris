# 俄羅斯方塊變異版

## 安裝與啟動

在專案根目錄執行：

```powershell
python -m pip install -r requirements.txt
python src_final/main.py
```

## 遊戲音訊

開始畫面使用 `assets/圖檔/背景.mp4` 與 `assets/音檔/原始音檔/-開場 -19.m4a`；遊戲進行時循環播放 `-輕快 -18.m4a`，遊戲結束時播放 `-失敗 -8.m4a`。這些音訊會由 FFmpeg 解碼，因此請保留 `imageio-ffmpeg` 依賴及上述素材檔案。

## 世界旋轉

世界旋轉仍會等目前方塊鎖定後才執行，並以約一秒的動畫呈現；動畫期間遊戲更新與方塊操作會暫停。

```text
project_name/
├── .gitignore              # Git 忽略設定
├── README.md               # 專案說明與教學
├── LICENSE                 # 授權協議
├── requirements.txt        # Python 依賴套件
├── src/
│   ├── main.py             # 入口檔案
│   ├── game_engine.py      # 遊戲核心邏輯
│   ├── block_handler.py    # 方塊處理
│   └── ui.py               # UI 層面
├── assets/                 # 圖片、音效等資源
├── docs/                   # 設計文件與說明
├── tests/                  # 測試檔案
├── config.yaml             # 配置文件
└── VERSION.txt             # 版本號
```

---

