#!/bin/bash
source /var/www/amazon_analytics/backend/myenv/bin/activate
cd /var/www/amazon_analytics/backend
nohup python3 -m uvicorn  app.main:app --host 127.0.0.1 --port 8000 --reload  log1.out 2>&1 &
echo "后台已启动，PID: $!"


cd /var/www/amazon_analytics/frontend
nohup npm run dev  > log2.out 2>&1 &
echo "前台已启动，PID: $!"