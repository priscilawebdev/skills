#!/bin/bash
# Shows: folder · model · context usage, e.g. "my-project · Opus 5.5 · 27.0k (3.0%)"
input=$(cat)
IFS=$'\x1f' read -r model dir tokens pct < <(echo "$input" | /usr/bin/jq -r '
  (.context_window.current_usage // null) as $u
  | (if $u == null then 0
     else (($u.input_tokens // 0) + ($u.cache_creation_input_tokens // 0) + ($u.cache_read_input_tokens // 0))
     end) as $t
  | (.context_window.context_window_size // 0) as $size
  | (.context_window.used_percentage
     // (if $size > 0 then ($t * 100 / $size) else 0 end)) as $p
  | ((.workspace.current_dir // .cwd // "") | split("/") | last // "") as $d
  | [(.model.display_name // "?"), $d, $t, $p] | map(tostring) | join("\u001f")' 2>/dev/null)
model=${model:-?}
tokens=${tokens:-0}
pct=${pct:-0}
printf '%s \033[2m·\033[0m %s \033[2m·\033[0m \033[1;33m%.1fk\033[0m \033[2m(%.1f%%)\033[0m' \
  "$dir" "$model" \
  "$(awk -v t="$tokens" 'BEGIN{printf "%.4f", t/1000}')" "$pct"
