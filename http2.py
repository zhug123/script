from flask import Flask, request, Response
import subprocess
import threading
import json
import pymysql
import socket
import requests

app = Flask(__name__)

# 获取本机外网 IP
def get_public_ip():
    try:
        return requests.get("https://api.ipify.org").text.strip()
    except:
        return "UNKNOWN"

# 插入任务模式到数据库（若不存在时插入）
def insert_task_mode(mode, port):
    try:
        connection = pymysql.connect(
            host='38.182.96.23',
            user='zhuguang',
            password='Pard3BBl6m',
            database='zhuguang',
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )

        with connection:
            with connection.cursor() as cursor:
                api_url = f"http://{get_public_ip()}:{port}"

                # 先查询是否存在
                check_sql = "SELECT id FROM task_modes WHERE name=%s AND type='L7'"
                cursor.execute(check_sql, (mode,))
                result = cursor.fetchone()

                if result:
                    print(f"[INFO] task_mode '{mode}' 已存在，跳过插入")
                else:
                    insert_sql = "INSERT INTO task_modes (name, type, api_url) VALUES (%s, %s, %s)"
                    cursor.execute(insert_sql, (mode, 'L7', api_url))
                    connection.commit()
                    print(f"[INFO] 成功插入 task_mode: {mode}, {api_url}")

    except Exception as e:
        print(f"[ERROR] 插入 task_modes 失败: {e}")

# 异步运行命令
def run_async(cmd):
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)

# 主路由触发命令执行
@app.route("/", methods=["GET"])
def trigger():
    try:
        url = request.args.get("url")
        port = request.args.get("port", "80")
        duration = request.args.get("duration", "60")
        mode = request.args.get("mode", "http2")

        if not url:
            return Response(json.dumps({"错误": "缺少必要参数：url"}, ensure_ascii=False), mimetype='application/json')

        cmd = f"cd /root/network && node http2.js {url} {duration} 5 64 proxies.txt"
        thread = threading.Thread(target=run_async, args=(cmd,))
        thread.start()

        resp = {
            "消息": "命令已提交后台执行",
            "执行命令": cmd
        }

        return Response(json.dumps(resp, ensure_ascii=False), mimetype='application/json')

    except Exception as e:
        error_resp = {"错误": str(e)}
        return Response(json.dumps(error_resp, ensure_ascii=False), mimetype='application/json')

if __name__ == "__main__":
    default_mode = "http2"
    flask_port = 5007
    insert_task_mode(default_mode, flask_port)
    app.run(host="0.0.0.0", port=flask_port)