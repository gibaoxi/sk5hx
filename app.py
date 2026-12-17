import socket
import threading
import struct
import time
from collections import defaultdict

HOST = "0.0.0.0"
PORT = 25020

USER = "gibaoxi"
PASS = "252624"

MAX_M = 100      
MAX_S = 10            
K_INT = 300   

curr_m = 0
s_map = defaultdict(int)
m_lock = threading.Lock()
k_active = False  

def k_run():
    while True:
        time.sleep(K_INT)
        with m_lock:
            a_s = len(s_map)
            print(f"\n--- [Log] {time.strftime('%Y-%m-%d %H:%M:%S')} ---")
            print(f"Status: {curr_m} / {MAX_M}")
            print(f"Nodes: {a_s}")
            if a_s > 0:
                top_s = sorted(s_map.items(), key=lambda x: x[1], reverse=True)[:3]
                print(f"Top: {top_s}")
            print("------------------------------------------\n")

def handle_link(link, addr):
    global curr_m
    sid = addr[0]
    is_ok = False  

    with m_lock:
        if curr_m < MAX_M and s_map[sid] < MAX_S:
            is_ok = True
            curr_m += 1
            s_map[sid] += 1

    if not is_ok:
        link.close()
        return

    try:
        link.recv(262)
        link.sendall(b"\x05\x02") 

        auth_raw = link.recv(512)
        if not auth_raw: return
        
        u_len = auth_raw[1]
        u_name = auth_raw[2:2+u_len].decode()
        p_len = auth_raw[2+u_len]
        p_word = auth_raw[3+u_len:3+u_len+p_len].decode()

        if u_name == USER and p_word == PASS:
            link.sendall(b"\x01\x00") 
        else:
            link.sendall(b"\x01\x01") 
            return

        p_data = link.recv(512)
        if not p_data: return
        
        p_type = p_data[3]
        if p_type == 1: 
            t_host = socket.inet_ntoa(p_data[4:8])
            t_port = struct.unpack(">H", p_data[8:10])[0]
        elif p_type == 3: 
            d_len = p_data[4]
            t_host = p_data[5:5+d_len].decode()
            t_port = struct.unpack(">H", p_data[5+d_len:7+d_len])[0]
        else:
            return

        remote_node = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        remote_node.settimeout(10) 
        remote_node.connect((t_host, t_port))
        link.sendall(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")

        def flow_move(src, dst):
            try:
                while True:
                    buf = src.recv(4096)
                    if not buf: break
                    dst.sendall(buf)
            except: pass
            finally:
                try: src.close()
                except: pass
                try: dst.close()
                except: pass

        t_node = threading.Thread(target=flow_move, args=(remote_node, link), daemon=True)
        t_node.start()
        flow_move(link, remote_node) 

    except Exception:
        pass
    finally:
        if is_ok:
            with m_lock:
                curr_m -= 1
                s_map[sid] -= 1
                if s_map[sid] <= 0:
                    del s_map[sid] 
        try: link.close()
        except: pass

def node_start():
    global k_active
    
    while True:
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) 
            srv.bind((HOST, PORT))
            srv.listen(100)
            
            if not k_active:
                threading.Thread(target=k_run, daemon=True).start()
                k_active = True

            print(f"Service online | Port: {PORT}")

            while True:
                link_obj, addr_obj = srv.accept()
                threading.Thread(target=handle_link, args=(link_obj, addr_obj), daemon=True).start()
                
        except Exception:
            time.sleep(5)
        finally:
            try: srv.close()
            except: pass

if __name__ == "__main__":
    node_start()