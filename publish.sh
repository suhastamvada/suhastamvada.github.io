#!/bin/bash
set -euo pipefail

# publish.sh — rebuild tamvada.me and push it live.
#
# To publish a new post:
#   1. Write content/posts/my-post.md  (file name = URL: tamvada.me/my-post)
#      starting with:
#        ---
#        title: My post
#        date: 2026-10-20
#        description: One sentence for link previews and the RSS feed.
#        ---
#   2. Run:  ./publish.sh "Publish: My post"
#
# Projects live in content/projects.json, the home page bio in content/home.html.
# build.py needs the markdown package once:  pip3 install markdown

cd "$(dirname "$0")"
python3 build.py
git add -A
git commit -m "${1:-Update site}"
git push
echo "Pushed. Live at https://tamvada.me in a minute or two."
