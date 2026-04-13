#!/bin/bash
# =============================================================
# 微信公众号草稿一键发布脚本
# 文章：科技速递 2026-04-08
# 使用方法：在终端执行  bash publish_20260408.sh
# =============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$SCRIPT_DIR/scripts"
ARTICLE_DIR="$SCRIPT_DIR/article_20260408"
ARTICLE_MD="$ARTICLE_DIR/article.md"
COVER_IMG="$ARTICLE_DIR/nvidia_rubin.jpg"

echo "======================================"
echo "  微信公众号自动发布 - Tech Daily"
echo "  日期：2026-04-08"
echo "======================================"
echo ""

# ── Step 1: 上传封面图 ──────────────────────────────────────
echo "[1/4] 上传封面图..."
THUMB_ID=$(python3 "$SCRIPTS/upload_thumb.py" "$COVER_IMG")
if [ -z "$THUMB_ID" ]; then
  echo "ERROR: 封面图上传失败，请检查图片格式（需 jpg/png ≤1MB）或 API 权限。"
  exit 1
fi
echo "     封面 thumb_media_id: $THUMB_ID"
echo ""

# ── Step 2: 上传正文图片 ────────────────────────────────────
echo "[2/4] 上传正文图片并构建映射..."
IMAGE_MAP="{}"
declare -A map

IMAGES=(
  "nvidia_rubin.jpg"
  "quantum_security.jpg"
  "apple_gemini.jpg"
  "openai_ipo.jpg"
  "ai_security_nist.jpg"
)

IMAGE_MAP_JSON="{"
first=true
for IMG in "${IMAGES[@]}"; do
  IMG_PATH="$ARTICLE_DIR/$IMG"
  if [ -f "$IMG_PATH" ]; then
    WX_URL=$(python3 "$SCRIPTS/upload_img.py" "$IMG_PATH")
    echo "     $IMG -> $WX_URL"
    if [ "$first" = true ]; then
      IMAGE_MAP_JSON+="\"$IMG\": \"$WX_URL\""
      first=false
    else
      IMAGE_MAP_JSON+=", \"$IMG\": \"$WX_URL\""
    fi
  fi
done
IMAGE_MAP_JSON+="}"

echo "$IMAGE_MAP_JSON" > /tmp/image_map_20260408.json
echo "     图片映射已保存至 /tmp/image_map_20260408.json"
echo ""

# ── Step 3: Markdown 转 HTML ────────────────────────────────
echo "[3/4] 转换 Markdown 为微信兼容 HTML..."
python3 "$SCRIPTS/md_to_html.py" "$ARTICLE_MD" \
  --image-map /tmp/image_map_20260408.json \
  > /tmp/article_20260408.html
echo "     HTML 已生成：/tmp/article_20260408.html"
echo ""

# ── Step 4: 上传草稿 ────────────────────────────────────────
echo "[4/4] 上传至微信公众号草稿箱..."
python3 "$SCRIPTS/upload_draft.py" \
  --title "科技速递：2026年4月8日全球顶级科技动态" \
  --html /tmp/article_20260408.html \
  --thumb-media-id "$THUMB_ID" \
  --author "Tech Daily" \
  --digest "NVIDIA Rubin超算发布、量子计算威胁加密体系、Apple选定Gemini驱动Siri、OpenAI年化营收破250亿冲刺IPO、NIST启动AI智能体安全标准"

echo ""
echo "======================================"
echo "  草稿已成功上传！"
echo "  请前往微信公众号后台查看：https://mp.weixin.qq.com"
echo "  路径：草稿箱 -> 科技速递：2026年4月8日全球顶级科技动态"
echo "======================================"
