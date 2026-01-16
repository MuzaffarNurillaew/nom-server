import struct
import sys
import socket
from typing import Any, List, Tuple

from app.models import Answer, DNSRequest, DNSResponse, Header, Question

HOST = "127.0.0.1"
PORT = 2053
FORWARD_SERVER_ENABLED = False
FORWARD_SERVER = (HOST, PORT)

def infinitely_recvfrom(sock: socket.socket) -> Tuple[bytes, Any]:
    while True:
        resp, addr = sock.recvfrom(512)
        if len(resp) != 0:
            return resp, addr
        

def main():
    FORWARD_SERVER_ENABLED = False
    FORWARD_SERVER = (HOST, PORT)
    
    if len(sys.argv) == 3 and sys.argv[1] == "--resolver":
        FORWARD_SERVER_ENABLED = True
        ip, port = sys.argv[2].split(":")
        FORWARD_SERVER = (ip, int(port))
    
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.bind((HOST, PORT))
    print(f"DNS server is listening on {HOST}:{PORT}")
    if FORWARD_SERVER_ENABLED:
        print(f"Forwarding the requests to {FORWARD_SERVER[0]}:{FORWARD_SERVER[1]}")
        
    while True:
        try:
            buf, source = udp_socket.recvfrom(512)
            req: DNSRequest = DNSRequest.from_bytes(buf)
            final_response = DNSResponse(req.header, req.questions, [])
            
            if FORWARD_SERVER_ENABLED:
                responses: List[DNSResponse] = []
                # if we have a single question, simply act as a proxy
                if req.header.question_count == 1:
                    udp_socket.sendto(buf, FORWARD_SERVER)
                    udp_socket.sendto(infinitely_recvfrom(udp_socket)[0], source)
                    continue
                # else send questions separately and construct into one response
                else:
                    for quest in req.questions:
                        request = DNSRequest()
                        request.header = req.header
                        request.header.question_count = 1
                        request.questions = [quest]
                        
                        request_bytes = request.to_bytes()
                        
                        udp_socket.sendto(request_bytes, FORWARD_SERVER)
                        resp, addr = infinitely_recvfrom(udp_socket)
                        responses.append(DNSResponse.from_bytes(resp))
                    
                    final_response.answers = list(map(lambda resp: resp.answers[0], responses))
                    
            else:
                for question in req.questions:
                    answer: Answer = Answer()
                    answer.name = question.name
                    answer.data = int("8").to_bytes(1) * 4
                    final_response.answers.append(answer)
                
            udp_socket.sendto(final_response.to_bytes(), source)
        except Exception as e:
            print(f"Error receiving data: {e}")
            raise


if __name__ == "__main__":
    main()
