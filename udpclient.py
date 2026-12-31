# udpclient.py  实验三 UDP socket 文件传输 —— 发送端（client）
# 学号：251006122   姓名：苏银燕
# GitHub 仓库：https://github.com/yssyss-maker/network-lab


from socket import *
import struct
import time
import sys

SERVER = ('127.0.0.1', 9000)   # 填 channel 的地址；不走 channel 就改成 9001
BLOCK_SIZE = 1024              # 每块 1024 字节
TIMEOUT = 2                    # 等 ACK 的超时时间：2 秒

# 要发送的文件名：取命令行第一个参数，没写就默认 send.txt
if len(sys.argv) > 1:
    filename = sys.argv[1]
else:
    filename = 'send.txt'

# 创建 UDP socket，并设置收 ACK 的超时时间为 2 秒
clientSocket = socket(AF_INET, SOCK_DGRAM)
clientSocket.settimeout(TIMEOUT)

# ---- 统计用的变量 ----
send_times = 0     # sendto 的总次数（含重传）
ack_count = 0      # 收到 ACK 的次数
retrans = 0        # 重传次数
block_count = 0    # 发了多少块（重复发的不多算）

start = time.time()   # 开始计时

# 用二进制只读方式打开文件，文本文件和 mp3/图片都能发
f = open(filename, 'rb')

seq = 0    # 块号，从 0 开始

while True:
    # 从文件读一块出来，最多 1024 字节
    # （文件刚好读完时这里会读到 b''，即 0 字节，正好当结束空块）
    chunk = f.read(BLOCK_SIZE)

    # 按 T1 格式拼包：8 字节头（块号 + 长度）+ 数据本身
    packet = struct.pack('!II', seq, len(chunk)) + chunk

    # ---- 发这一块，并等它的 ACK；超时就重传同一块 ----
    while True:
        clientSocket.sendto(packet, SERVER)
        send_times = send_times + 1
        try:
            # 等 ACK，最多等 2 秒；ACK 里是 4 字节块号
            ack_data, _ = clientSocket.recvfrom(1024)
            ack, = struct.unpack('!I', ack_data)
            if ack == seq:
                # 收到对第 seq 块的确认，这一块成功
                ack_count = ack_count + 1
                break
            # 如果 ack 不是这一块（正常不会出现），当作没收到，接着重发

        except timeout:
            # 2 秒没等到 ACK：认为包丢了，重传这一块
            # （注意：如果最后一块的 ACK 丢了，server 已经退出没人回 ACK，
            #   这里会一直重传 —— T3 报告里要如实写的现象）
            retrans = retrans + 1
            print('第', seq, '块超时，重传（第', retrans, '次重传）')

    block_count = block_count + 1
    print('已发送第', seq, '块，', len(chunk), '字节，并收到 ACK')

    seq = seq + 1

    # 最后一块长度不足 1024（含 0 字节的空结束块），全部发完
    if len(chunk) < BLOCK_SIZE:
        break

f.close()
clientSocket.close()
elapsed = time.time() - start

print('---------------- 统计 ----------------')
print('发送块数：', block_count)
print('sendto 次数（含重传）：', send_times)
print('收到 ACK 数：', ack_count)
print('重传次数：', retrans)
print('总用时：', round(elapsed, 2), '秒')