#!/bin/bash
# sync public/ to the gh-pages branch
set -e
cd /home/user/design-pages
find . -mindepth 1 -maxdepth 1 ! -name .git ! -name .nojekyll -exec rm -rf {} +; cp -r /home/user/design/election-2026/public/. ./
touch .nojekyll
sed -i -E "s/\?v=[0-9]+/?v=$(date +%s)/g" index.html
git add -A
git -c user.name=election-bot -c user.email=bot@localhost commit -qm "update $(date -u +%H:%M)" || exit 0
git push -q origin HEAD:gh-pages
echo pushed
