# Tetris

## Windows 一鍵安裝

可直接使用獨立安裝檔 `dist\Tetris.exe`，不需要另外安裝 Python。
第一次執行時，程式會自行解包並啟動遊戲。

若要重新建置獨立安裝檔，可執行 `build_installer.bat`。

原本的 Python 安裝方式：

1. 確認電腦已安裝 Python 3，並可連上網路。
2. 在專案根目錄雙擊 `install.bat`。
3. 安裝程式會建立 `.venv/`，並只安裝 `requirements.txt` 列出的執行依賴。

安裝完成後，可用以下命令啟動遊戲：

```powershell
.\.venv\Scripts\python.exe .\src\main.py
## 遊戲音訊

開始畫面使用 `assets/圖檔/背景.mp4` 與 `assets/音檔/原始音檔/-開場 -19.m4a`；遊戲進行時循環播放 `-輕快 -18.m4a`，遊戲結束時播放 `-失敗 -8.m4a`。這些音訊會由 FFmpeg 解碼，因此請保留 `imageio-ffmpeg` 依賴及上述素材檔案。

## 世界旋轉

世界旋轉仍會等目前方塊鎖定後才執行，並以約一秒的動畫呈現；動畫期間遊戲更新與方塊操作會暫停。

```text
project_name/
├── .gitignore              # Git 忽略設定
├── README.md               # 專案說明與教學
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

`src_before_debug/` 僅保留作為歷史紀錄，不會用於安裝或啟動遊戲。

## 專案目錄

- `README.md`：專案說明與目錄索引。
- `.gitignore`：忽略虛擬環境與 Python 快取檔。
- `install.bat`：Windows 一鍵安裝 Python 相依套件。
- `requirements.txt`：Python 相依套件。
- `.venv/`：安裝程式建立的本機 Python 虛擬環境，不納入版控。
- `.vscode/`：VS Code 工作區設定。
  - `settings.json`
- `assets/`：遊戲使用的圖片、影片與音訊素材。
  - `圖檔/`
    - `一般方塊.png`
    - `固定方塊.png`
    - `流沙方塊.png`
    - `大木板.png`
    - `細木板.png`
    - `白紙.jpeg`
    - `背景.png`
    - `背景.mp4`
  - `音檔/`
    - `原始音檔/`
      - `-失敗 -8.m4a`
      - `-高昂 -9.m4a`
      - `-開場 -19.m4a`
      - `-輕快 -13.m4a`
      - `-輕快 -18.m4a`
      - `-熱血 -07.m4a`
      - `11月24日 16-30.m4a`
      - `Combo次數一個音階一種combo.m4a`
- `src/`：正式使用的遊戲程式。
  - `main.py`：遊戲入口與主流程。
  - `game_engine.py`：遊戲核心邏輯。
  - `block_handler.py`：方塊生成與處理。
  - `ui.py`：遊戲畫面、視窗與音訊功能。
  - `test_game_logic.py`：遊戲邏輯自動化測試。
  - `簡介.md`：遊戲操作與功能介紹。
- `src_before_debug/`：除錯前的程式與文件紀錄，保留作為歷史參考，不是正式執行版本。
  - `main.py`
  - `game_engine.py`
  - `block_handler.py`
  - `ui.py`
  - `簡介.md`
  - `game_engine和main.py的使用說明.txt`
  - `special_block_chance使用說明.txt`

> `__pycache__/` 是 Python 執行時產生的快取資料夾，未列入目錄索引。
