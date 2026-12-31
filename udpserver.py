
# udpserver.py  实验三 UDP socket 文件传输 —— 接收端（server）
# 学号：251006122   姓名：苏银燕
# GitHub 仓库：https://github.com/yssyss-maker/network-lab

from socket import *
import struct

LISTEN_PORT = 9001        # 本程序监听的端口
SAVE_FILE = 'recv.txt'    # 收到的文件存成什么名字
BLOCK_SIZE = 1024         # 每块数据 1024 字节


# 创建 UDP socket，并绑定端口（server 必须先 bind 再收包）
serverSocket = socket(AF_INET, SOCK_DGRAM)
serverSocket.bind(('', LISTEN_PORT))
print('server 已启动，监听端口', LISTEN_PORT)

# 用二进制写模式打开文件，收到的数据块按顺序写进去
f = open(SAVE_FILE, 'wb')

expected_seq = 0          # 下一个期望收到的块号，从 0 开始
total_blocks = 0          # 实际写进文件的块数

while True:
    # 收一个 UDP 数据报。缓冲区给 65535，给小了会把块截断
    data, addr = serverSocket.recvfrom(65535)

    # 先解出头部 8 字节：块号 seq + 数据长度 len
    seq, length = struct.unpack('!II', data[:8])
    # 头部后面紧跟的就是数据本身
    chunk = data[8:8 + length]

    if seq == expected_seq:
        # ---- 正是期望的块，正常收到 ----

        # 长度为 0 的空块：文件大小正好是 1024 整数倍时，client 发来收尾
        if length == 0:
            serverSocket.sendto(struct.pack('!I', seq), addr)   # 回 ACK
            print('收到结束空块（seq =', seq, '），传输完成')
            break

        # 把这一块写进文件
        f.write(chunk)
        total_blocks = total_blocks + 1
        print('收到第', seq, '块，', length, '字节')

        # 回 ACK：告诉 client 第 seq 块已经收到
        serverSocket.sendto(struct.pack('!I', seq), addr)

        expected_seq = expected_seq + 1

        # 最后一块长度不足 1024 字节，说明文件传完了
        if length < BLOCK_SIZE:
            print('收到最后一块（长度', length, '字节），传输完成')
            break

    elif seq < expected_seq:
        # ---- 重复块：seq 比期望的小，说明这块以前已经收过了 ----
        # 原因：上次回的 ACK 丢了，client 超时把同一块又发了一遍
        # 处理：文件不再重复写（跳过），但 ACK 照常再回一次，让 client 往前走
        print('收到重复的第', seq, '块（已收过），不写文件，只重发 ACK')
        serverSocket.sendto(struct.pack('!I', seq), addr)

    else:
        # ---- seq > expected_seq：停等协议下正常不会出现 ----
        # 比如块乱序到达时可能有这种情况，直接忽略、不回 ACK
        print('收到意外块号 seq =', seq, '，期望', expected_seq, '，忽略')

# 收尾：关文件、关 socket
f.close()
serverSocket.close()
print('共写入', total_blocks, '块，文件已保存为', SAVE_FILE)