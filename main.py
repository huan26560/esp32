# ========== 配置区域（改成你的）==========
WIFI_SSID = "Xiaomi_8410"
WIFI_PASS = "19981009huan"

GITHUB_USER = "你的GitHub用户名"      # 例如: "zhangsan"
GITHUB_REPO = "你的仓库名"             # 例如: "esp32-project"
GITHUB_BRANCH = "main"                # 分支名
SCRIPT_PATH = "main.py"               # 仓库里的脚本路径

VERSION_MARKER = "# VERSION:"
UPDATE_TRIGGER = "UPDATE"
CHECK_INTERVAL = 300                  # 5分钟检查一次（秒）

# ========== 导入 ==========
import network
import urequests
import machine
import time
import os
import sys

# ========== WiFi连接 ==========
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("连接WiFi:", WIFI_SSID)
        wlan.connect(WIFI_SSID, WIFI_PASS)
        timeout = 0
        while not wlan.isconnected() and timeout < 20:
            time.sleep(0.5)
            timeout += 1
    if wlan.isconnected():
        print("WiFi已连接, IP:", wlan.ifconfig()[0])
        return True
    else:
        print("WiFi连接失败")
        return False

# ========== 从GitHub获取脚本 ==========
def fetch_from_github():
    # GitHub raw 文件链接
    url = f"https://raw.githubusercontent.com/{GITHUB_USER}/{GITHUB_REPO}/{GITHUB_BRANCH}/{SCRIPT_PATH}"
    print("请求:", url)
    try:
        r = urequests.get(url, timeout=15)
        if r.status_code == 200:
            code = r.text
            r.close()
            return code
        else:
            print("GitHub返回错误码:", r.status_code)
            r.close()
            return None
    except Exception as e:
        print("网络请求失败:", e)
        return None

# ========== 提取版本标记 ==========
def get_version(code):
    if not code:
        return None
    for line in code.split('\n'):
        stripped = line.strip()
        if stripped.startswith(VERSION_MARKER):
            return stripped
    return None

# ========== 检查是否需要更新 ==========
def need_update(new_code):
    new_ver = get_version(new_code)
    if not new_ver:
        print("远程脚本无版本标记，跳过")
        return False
    
    print("远程版本:", new_ver)
    
    # 检查是否有 UPDATE 触发词
    if UPDATE_TRIGGER not in new_ver.upper():
        print("无UPDATE标记，不更新")
        return False
    
    # 读取本地版本
    try:
        with open("main.py", "r") as f:
            local_code = f.read()
        local_ver = get_version(local_code)
        print("本地版本:", local_ver)
    except:
        local_ver = None
        print("本地无版本或读取失败")
    
    # 版本不同才更新
    if new_ver != local_ver:
        print("版本不同且含UPDATE标记，准备更新!")
        return True
    else:
        print("版本相同，无需更新")
        return False

# ========== 执行更新 ==========
def do_update(new_code):
    try:
        # 备份旧版本
        try:
            if os.path.exists("main.py.bak"):
                os.remove("main.py.bak")
            os.rename("main.py", "main.py.bak")
            print("已备份旧版本到 main.py.bak")
        except Exception as e:
            print("备份失败（可能首次运行）:", e)
        
        # 写入新版本
        with open("main.py", "w") as f:
            f.write(new_code)
        print("新版本已写入")
        
        # 重启
        print("3秒后重启...")
        time.sleep(3)
        machine.reset()
        
    except Exception as e:
        print("更新失败:", e)
        # 尝试恢复备份
        try:
            if os.path.exists("main.py.bak"):
                os.rename("main.py.bak", "main.py")
                print("已恢复旧版本")
        except:
            pass

# ========== 主程序 ==========
def main():
    print("=" * 40)
    print("ESP32-C3 GitHub无线更新启动")
    print("=" * 40)
    
    # 连接WiFi
    if not connect_wifi():
        print("WiFi失败，5秒后重试...")
        time.sleep(5)
        machine.reset()
    
    # 首次检查更新
    print("\n--- 检查更新 ---")
    new_code = fetch_from_github()
    if new_code and need_update(new_code):
        do_update(new_code)
    
    print("\n--- 开始运行业务代码 ---")
    
    # ========== 你的业务代码放这里 ==========
    # 示例：LED闪烁
    from machine import Pin
    led = Pin(8, Pin.OUT)  # C3开发板常用GPIO8
    
    counter = 0
    while True:
        led.value(1)
        time.sleep(0.5)
        led.value(0)
        time.sleep(0.5)
        counter += 1
        
        # 每CHECK_INTERVAL秒检查一次更新
        if counter % (CHECK_INTERVAL * 2) == 0:
            print("\n--- 定时检查更新 ---")
            new_code = fetch_from_github()
            if new_code and need_update(new_code):
                do_update(new_code)
            counter = 0

# 启动
main()