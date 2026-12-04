#!/bin/bash
cd /home/user/PRAUTO
while pgrep -f "fast_research/step2_reach" >/dev/null; do sleep 20; done
python3 -u fast_research/step2b_uk.py > data/fast/step2b.log 2>&1
python3 -u fast_research/step3_links.py > data/fast/step3.log 2>&1
python3 -u fast_research/step4_products.py > data/fast/step4.log 2>&1
echo CHAIN-DONE >> data/fast/step4.log
