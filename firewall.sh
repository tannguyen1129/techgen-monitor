#!/bin/bash

# IP của UMTOJ (Thay bằng IP thật server bạn ping được)
UMTOJ_IP="203.210.213.198" 

# 1. Cho phép traffic nội bộ (để VS Code chạy được)
iptables -A OUTPUT -o lo -j ACCEPT

# 2. [QUAN TRỌNG - FIX LỖI TIMEOUT] 
# Cho phép server trả lời lại các kết nối đang tồn tại (như trình duyệt của bạn)
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 3. Cho phép kết nối tới UMTOJ (để nộp bài, xem đề)
iptables -A OUTPUT -d $UMTOJ_IP -p tcp --dport 443 -j ACCEPT
iptables -A OUTPUT -d $UMTOJ_IP -p tcp --dport 80 -j ACCEPT

# 4. Cho phép DNS (Nếu cần phân giải tên miền)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT

# 5. CHẶN TẤT CẢ CÁC KẾT NỐI RA NGOÀI CÒN LẠI
iptables -P OUTPUT DROP

iptables -A OUTPUT -j LOG --log-prefix "CHEAT_DETECTED: " --log-level 4