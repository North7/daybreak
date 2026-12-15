#!/usr/bin/env bash
# 2026-12-15 使用者：「整體看看現在產品有什麼問題」→「全都做」。每日更新兩週失敗 4 次，其中兩種是推送撞車：
#   1. 回覆、長文 session 剛好在 pull 和 push 之間推了提交 → push 被拒（一次 pull 就推，沒有重試）
#   2. 合併 PR 後 share.yml 重建網站檔案，和每日更新的網站檔案同時改 → rebase 衝突，整個工作失敗
# 這支腳本取代各工作裡的「git pull --rebase --autostash; git push」：
#   - 推不上去就重新 pull 再推，最多 5 次，間隔越來越長
#   - rebase 衝突只發生在建站產生的檔案時，先用這次自己建的版本，再照合併後的原始資料重建一次（REBUILD 指令），修正提交後再推
#   - 衝突碰到其他檔案（真的資料）就照舊停下來、工作失敗，不自動挑邊
# 用法：.github/ci_push.sh [重建指令]，例如 .github/ci_push.sh "python3 pipeline/next/build.py"
set -u
REBUILD="${1:-}"
GEN='^(app/index\.html|index\.html|data/next(-[a-z0-9]+)?\.js|data/intro\.js|data/sigcards\.json|sitemap\.xml|llms\.txt|latest(\.en)?\.md|data/leans\.json|data/card_born\.json)$'
GEN_PATHS="app/index.html index.html data/next.js data/next-*.js data/intro.js data/sigcards.json sitemap.xml llms.txt latest.md latest.en.md data/leans.json data/card_born.json"

for i in 1 2 3 4 5; do
  if ! git pull --rebase --autostash; then
    while true; do
      U=$(git diff --name-only --diff-filter=U)
      [ -z "$U" ] && break
      bad=$(echo "$U" | grep -Ev "$GEN" || true)
      if [ -n "$bad" ]; then echo "::error title=推送衝突::這些檔案兩邊都改了、不是建站產生的檔案，不自動處理：$bad"; git rebase --abort || true; exit 1; fi
      echo "建站檔案衝突，先用這次建的版本：$U"
      # rebase 時 --theirs 是正在重放的這次提交（我們這次建的）
      echo "$U" | xargs git checkout --theirs --
      echo "$U" | xargs git add --
      GIT_EDITOR=true git rebase --continue || true
      git rev-parse -q --verify REBASE_HEAD >/dev/null || break
    done
    if [ -n "$REBUILD" ]; then
      echo "照合併後的資料重建網站：$REBUILD"
      if bash -c "$REBUILD"; then
        for f in $GEN_PATHS; do [ -e "$f" ] && git add -- "$f"; done   # 一個一個加：沒有的檔案（例如 data/next-*.js 沒對到）會讓整串 git add 失敗
        git diff --cached --quiet || git commit --amend --no-edit
      else
        echo "::warning title=重建失敗::合併後重建沒成功，先推這次建的版本，下一次建站會補上"
      fi
    fi
  fi
  if git push; then echo "推送成功（第 $i 次）"; exit 0; fi
  echo "推送被拒，$((i * 8)) 秒後重試"
  sleep $((i * 8))
done
echo "::error title=推送失敗::重試 5 次都推不上去"
exit 1
