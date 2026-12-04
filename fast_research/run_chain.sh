#!/bin/bash
cd /home/user/PRAUTO
export PYTHONPATH=fast_research:competitor_list:product_research
python3 -u fast_research/step2b_uk.py > data/fast/step2b.log 2>&1
python3 -u fast_research/step3_links.py > data/fast/step3.log 2>&1
python3 -u fast_research/step4_products.py > data/fast/step4.log 2>&1
echo CHAIN-DONE >> data/fast/step4.log
