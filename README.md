# pages-redirect

GitHub Pages（north7.github.io/daybreak）只放這一頁轉址：任何舊網址都帶到 https://daybreak.aronlab.dev 的同一個位置（路徑、查詢字串、# 都保留）。
2026-11-16 使用者決定 github.io 不再和 Cloudflare 並行部署，改成只剩轉址頁，舊貼文和書籤的連結照樣能用。

這個分支和 main 沒有共同歷史，平常不用動；網站本身在 main，部署到 Cloudflare Pages。

2026-12-03：使用者問為什麼 Google 搜到 GitHub 而不是主站。轉址改成 0 秒跳轉、拿掉 noindex（原本和 canonical 互相衝突），舊網站有過的獨立頁（case-study/、case-study/en/、intro/、classic.html、post.html）各放一個真的檔案（回 200，canonical 指到新網址的對應頁），其他路徑照舊由 404.html 帶過去。
