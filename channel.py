# channel.py — 夹在 client 和 server 之间的，捣乱用的，可能会丢包、差错
#
# 拓扑:   client —> channel(9000) —> server(9001)
#
# 用法（三步）:
#   1. 先启动 server（监听 9001）
#   2. 再运行本程序:   python channel.py
#   3. client 把“server 地址”填成 127.0.0.1:9000
#
# 本程序收到的每个包，先按下面几个开关，使坏，再转手发出去。
# 丢哪些包由 seed 决定: seed 填你的学号，每个人都不一样。

from socket import *
import random
import threading

# =========== 实验设置（要改就改这里） ===========

loss    = 0.0       # 丢包率: 0~1。填 0.05 表示丢 5%
delay   = 0         # 时延: 毫秒。每个包都晚这么多毫秒再转发
reorder = 0.0       # 乱序率: 0~1。被选中的包额外多等 0.03~0.12 秒
dup     = 0.0       # 重复率: 0~1。被选中的包会再发一份一模一样的
seed    = 251006122        # 随机种子: 填我的学号

listen_port = 9000  # channel 自己监听的端口
server_port = 9001  # 真 server 的端口

# ================================================

rng = random.Random(seed)      # 随机数发生器。seed 固定，每次丢的包都一样

channelSocket = socket(AF_INET, SOCK_DGRAM)
channelSocket.bind(('', listen_port))
print('channel 已启动，监听端口', listen_port, '，转发到端口', server_port)

serverAddr = ('127.0.0.1', server_port)
clientAddr = None              # 第一个发包的记为 client
dropped = 0                    # 已经丢了多少个包

while True:
    data, addr = channelSocket.recvfrom(65535)   # 收到一个 UDP 数据报

    if clientAddr is None:
        clientAddr = addr          # 第一次发包的记为 client
        print('client 已接入: ', addr)

    # 判断这个包是谁发的: client 发的转给 server，server 发的转回 client
    if addr == clientAddr:
        destAddr = serverAddr
    else:
        destAddr = clientAddr

    # --- 使坏1: 丢包。这个包直接扔掉，就像它从来没出现过 ---
    if rng.random() < loss:
        dropped = dropped + 1
        print('丢掉一个包 (已丢', dropped, '个)')
        continue

    # --- 使坏2: 重复。先偷偷多发一份一模一样的 ---
    if rng.random() < dup:
        channelSocket.sendto(data, destAddr)

    # --- 使坏3: 时延和乱序 ---
    wait = delay / 1000                    # 毫秒换算成秒
    if rng.random() < reorder:
        wait = wait + rng.uniform(0.03, 0.12)    # 让这个包额外多等一会儿，后发的就跑到它前面去了

    if wait > 0:
        # threading.Timer: 定一个闹钟，wait 秒之后才执行发送这一句。
        # 被延迟的包在“闹钟”里等着，不会挡住后面包的收发。
        timer = threading.Timer(wait, channelSocket.sendto, args=(data, destAddr))
        timer.start()
    else:
        channelSocket.sendto(data, destAddr)