#!/bin/bash

C_CYAN="\033[1;36m"
C_GREEN="\033[1;32m"
C_YELLOW="\033[1;33m"
C_GRAY="\033[0;37m"
C_RESET="\033[0m"

read -p "👉 请输入路由器 IP 地址 [默认: 192.168.50.1]: " INPUT_IP
ROUTER_IP="${INPUT_IP:-192.168.50.1}"

while [ -z "$ROUTER_USER" ]; do
  read -p "👉 请输入 SSH 用户名: " ROUTER_USER
  if [ -z "$ROUTER_USER" ]; then
    echo -e "${C_YELLOW}[!] 用户名不能为空，请输入您的 SSH 用户名${C_RESET}"
  fi
done

echo -e "\n正在连接 ${ROUTER_USER}@${ROUTER_IP} 并执行诊断...\n"

ssh -o ConnectTimeout=8 -o StrictHostKeyChecking=no ${ROUTER_USER}@${ROUTER_IP} "sh -s" << 'REMOTE_SCRIPT'
TMP="/tmp/mlo_scan.tmp"
trap 'rm -f "$TMP"' EXIT INT TERM
rm -f "$TMP"

C_CYAN="\033[1;36m"
C_GREEN="\033[1;32m"
C_YELLOW="\033[1;33m"
C_GRAY="\033[0;37m"
C_RESET="\033[0m"

printf "${C_CYAN}==================================================${C_RESET}\n"
printf "       ${C_GREEN}ASUSWRT MLO 状态诊断工具 v1.0${C_RESET}\n"
printf "${C_CYAN}==================================================${C_RESET}\n"

for iface in wl1.1 wl2.1 wl3.1 wl0.1 wl1 wl2 wl3 wl0; do
  wl -i $iface bss 2>/dev/null >/dev/null || continue
  macs=$(wl -i $iface assoclist 2>/dev/null | awk '{print $2}')
  [ -z "$macs" ] && continue
  
  for mac in $macs; do
    info=$(wl -i $iface sta_info $mac 2>/dev/null)
    [ -z "$info" ] && continue
    
    if echo "$info" | grep -q "MLO: peer mld address"; then
      mld_mac=$(echo "$info" | grep "MLO: peer mld address" | awk '{print $NF}')
      rssi=$(echo "$info" | grep "smoothed rssi" | awk '{print $3}')
      tx_raw=$(echo "$info" | grep "rate of last tx pkt:" | awk -F': ' '{print $2}')
      rx_raw=$(echo "$info" | grep "rate of last rx pkt:" | awk -F': ' '{print $2}')
      
      case "$iface" in
        wl0*) band="2.4GHz" ;;
        wl1*) band="5GHz-1 / 5.2G" ;;
        wl2*) band="5GHz-2 / 5.8G" ;;
        wl3*) band="6GHz" ;;
        *)    band="未知频段" ;;
      esac
      
      if echo "$info" | grep -q "eml capabilities : 0x0"; then
        mode="STR"
      else
        mode="eMLSR"
      fi
      
      links=$(echo "$info" | grep "link_id" | grep -E "bw|mcs" | sed 's/^[ \t]*//' | sort -u | tr '\n' ';')
      
      echo "${mld_mac}|${iface}|${band}|${mac}|${rssi:-0}|${rx_raw:-0}|${tx_raw:-0}|${mode}|${links}" >> "$TMP"
    fi
  done
done

if [ -s "$TMP" ]; then
  mlds=$(awk -F'|' '{print $1}' "$TMP" | sort -u)
  for mld in $mlds; do
    mode=$(grep "^${mld}|" "$TMP" | head -n 1 | awk -F'|' '{print $8}')
    link_cnt=$(grep -c "^${mld}|" "$TMP")
    
    # 全局池化：汇总该 MLD 下所有接口收集到的 link_id 协商参数
    mld_all_links=$(grep "^${mld}|" "$TMP" | awk -F'|' '{print $9}' | tr ';' '\n' | sort -u)
    
    printf "\n[✓] MLO 聚合设备 : ${C_GREEN}%s${C_RESET}\n" "$mld"
    printf "  • 运行模式   : ${C_YELLOW}%s${C_RESET}\n" "$mode"
    printf "  • 关联子链路 : ${C_GREEN}%s 条${C_RESET}\n" "$link_cnt"
    printf "  ${C_CYAN}─────────────── 链路明细 ───────────────${C_RESET}\n"
    
    curr=0
    grep "^${mld}|" "$TMP" | while IFS='|' read -r _mld iface band mac rssi rx_raw tx_raw _mode links; do
      curr=$((curr + 1))
      rx_fmt=$(echo "$rx_raw" | awk '{if ($2=="kbps") printf "%.1f Mbps", $1/1000; else print $0}')
      tx_fmt=$(echo "$tx_raw" | awk -F' - ' '{
        split($1, a, " ");
        val1 = (a[2]=="kbps") ? sprintf("%.1f Mbps", a[1]/1000) : $1;
        if (NF>1) {
          split($2, b, " ");
          val2 = (b[2]=="kbps") ? sprintf("%.1f Mbps", b[1]/1000) : $2;
          printf "%s / %s", val1, val2;
        } else {
          printf "%s", val1;
        }
      }')
      
      if [ "$curr" -eq 1 ]; then
        printf "  ┌─ 频段/接口: ${C_YELLOW}%s${C_RESET} (%s) [${C_GRAY}%s${C_RESET}]\n" "$band" "$iface" "$mac"
      else
        printf "  │\n"
        printf "  ├─ 频段/接口: ${C_YELLOW}%s${C_RESET} (%s) [${C_GRAY}%s${C_RESET}]\n" "$band" "$iface" "$mac"
      fi
      
      [ "$rssi" != "0" ] && [ "$rssi" != "N/A" ] && printf "  │  • 信号强度 : %s dBm\n" "$rssi"
      [ "$rx_fmt" != "0.0 Mbps" ] && [ "$rx_fmt" != "0" ] && printf "  │  • 下行速率 : %s\n" "$rx_fmt"
      printf "  │  • 发包速率 : %s\n" "$tx_fmt"
      
      case "$iface" in
        wl1*) target_id="link_id\[0\]" ;;
        wl2*) target_id="link_id\[1\]" ;;
        wl3*) target_id="link_id\[2\]" ;;
        wl0*) target_id="link_id\[3\]" ;;
        *)    target_id="link_id" ;;
      esac
      
      # 从 mld_all_links 中按 target_id 准确匹配对应频段的协商参数
      target_link=$(echo "$mld_all_links" | grep "$target_id")
      
      if [ -n "$target_link" ]; then
        printf "  │  • 协商参数 :\n"
        echo "$target_link" | while read -r l; do
          if [ -n "$l" ]; then
            cleaned=$(echo "$l" | awk '{
              link_id=$1;
              bw="未知频宽"; mcs="MCS?"; nss="Nss?";
              for(i=1;i<=NF;i++){
                if($i ~ /^bw/) bw=substr($i,3) "MHz";
                if($i=="mcs") mcs="MCS " $(i+1);
                if($i=="Nss") nss=$(i+1) "x" $(i+1) " MIMO";
              }
              printf "%s %s | %s | %s", link_id, bw, mcs, nss;
            }')
            printf "  │    - %s\n" "$cleaned"
          fi
        done
      fi
      
      if [ "$curr" -eq "$link_cnt" ]; then
        printf "  └──────────────────────────────────────\n"
      fi
    done
    printf "${C_CYAN}--------------------------------------------------${C_RESET}\n"
  done
else
  printf "\n[!] 未检测到 MLO 活跃设备（请确保终端已亮屏并产生流量）\n\n"
fi

REMOTE_SCRIPT
