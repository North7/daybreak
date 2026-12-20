#!/usr/bin/env bash
# 2026-12-20 repo 瘦身（產品檢視第 4 項，使用者：「照方案另開一輪」）。
# main 每週長 150 MB 左右，三分之二是機器每次重寫的大檔（latest.json、各頁資料、app/index.html、兩個快取）。
# 這些檔改放 site-data 分支：永遠只有一個提交（每次覆蓋、不留歷史），清單在 .github/site-data.txt。
#
#   site_data.sh pull   把 site-data 上的檔解到工作目錄（不動 git 的索引），並記下每個檔的雜湊（推的時候用來認哪些是這次改的）
#   site_data.sh push   把這次改過的清單內檔案疊到 site-data 最新的樹上，做成單一提交強推（--force-with-lease，撞車重試 5 次）
#                       沒有先 pull 過就把清單內的檔全部照工作目錄寫上去；推了東西會寫 changed=true 到 GITHUB_OUTPUT（流程用來決定要不要部署）
#
# 兩個流程同時跑：各自只疊自己改過的檔，不會把對方剛推的蓋回舊版；同一個檔兩邊都改，後推的贏（建站的檔本來就是後建的對）。
set -u
cd "$(git rev-parse --show-toplevel)"
LIST=.github/site-data.txt
BR=site-data
TMP="${RUNNER_TEMP:-${TMPDIR:-/tmp}}"
SNAP="$TMP/site-data.snap"

files() {   # 清單展開成工作目錄裡實際存在的檔
  grep -v '^\s*#' "$LIST" | grep -v '^\s*$' | while read -r pat; do
    for f in $pat; do [ -f "$f" ] && echo "$f"; done
  done | sort -u
}

case "${1:-}" in
pull)
  if ! git fetch -q --depth 1 origin "$BR" 2>/dev/null; then echo "site-data 分支還沒有，略過"; exit 0; fi
  sha=$(git rev-parse FETCH_HEAD)
  git archive "$sha" | tar -x
  : > "$SNAP"; files | while read -r f; do echo "$(git hash-object "$f") $f"; done >> "$SNAP"
  echo "site-data $sha 解開，$(wc -l < "$SNAP" | tr -d ' ') 個檔"
  ;;
push)
  for i in 1 2 3 4 5; do
    base=""; git fetch -q --depth 1 origin "$BR" 2>/dev/null && base=$(git rev-parse FETCH_HEAD)
    export GIT_INDEX_FILE="$TMP/site-data.index"; rm -f "$GIT_INDEX_FILE"
    [ -n "$base" ] && git read-tree "$base"
    n=0
    while read -r f; do
      [ -z "$f" ] && continue
      h=$(git hash-object "$f")
      if [ -f "$SNAP" ] && grep -qx "$h $f" "$SNAP"; then continue; fi   # pull 之後沒動過：不是這次改的，留 site-data 上現在的版本
      git update-index --add --cacheinfo 100644,"$(git hash-object -w "$f")","$f"; n=$((n + 1))
    done <<< "$(files)"
    if [ -f "$SNAP" ]; then   # pull 時有、現在沒了的檔（例如少了一頁）：從 site-data 拿掉
      while read -r _ f; do [ -n "$f" ] && [ ! -f "$f" ] && git update-index --force-remove "$f" 2>/dev/null || true; done < "$SNAP"
    fi
    tree=$(git write-tree)
    if [ -n "$base" ] && [ "$tree" = "$(git rev-parse "$base^{tree}")" ]; then unset GIT_INDEX_FILE; echo "site-data 沒有變"; exit 0; fi
    commit=$(git -c user.name="apogee-bot" -c user.email="apogee-bot@users.noreply.github.com" commit-tree "$tree" -m "site data: $(date -u +%FT%TZ)（${GITHUB_WORKFLOW:-local} ${GITHUB_RUN_ID:-}）")
    unset GIT_INDEX_FILE
    if [ -n "$base" ]; then lease="--force-with-lease=refs/heads/$BR:$base"; else lease=""; fi
    if git push -q $lease origin "$commit:refs/heads/$BR"; then echo "site-data 推送成功（第 $i 次，這次寫了 $n 個檔）→ $commit"; [ -n "${GITHUB_OUTPUT:-}" ] && echo "changed=true" >> "$GITHUB_OUTPUT"; exit 0; fi
    echo "site-data 被別的流程先推了，$((i * 5)) 秒後重疊一次"; sleep $((i * 5))
  done
  echo "::error title=site-data 推送失敗::重試 5 次都推不上去"; exit 1
  ;;
*) echo "用法：site_data.sh pull|push"; exit 2 ;;
esac
