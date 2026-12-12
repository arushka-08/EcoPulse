#!/bin/sh
# Фронтенд деплой build-қадамы (Render Static Site / Netlify / Vercel).
# API_BASE_URL environment variable-дан config.js жасайды.
#   API_BASE_URL=https://ecopulse-api.onrender.com  sh build.sh
set -e
URL="${API_BASE_URL:-}"
# "ecopulse-api.onrender.com" сияқты тек host берілсе, https:// қосамыз
case "$URL" in
  ""|http://*|https://*) ;;
  *) URL="https://$URL" ;;
esac
URL="${URL%/}"
printf '/* build.sh арқылы жасалған */\nwindow.ECOPULSE_API_BASE = "%s";\n' "$URL" > config.js
echo "config.js -> API_BASE = '${URL:-<same origin>}'"
