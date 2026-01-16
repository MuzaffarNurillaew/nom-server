import sys
import socket
from typing import List, Tuple

from app.models import Answer, DNSRequest, DNSResponse, Header, Question

HOST = "127.0.0.1"
PORT = 2053
FORWARD_SERVER_ENABLED = False
FORWARD_SERVER = (HOST, PORT)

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
            req = DNSRequest.from_bytes(buf)
            print(f"org req id: {req.header.id}")
            if FORWARD_SERVER_ENABLED:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                responses: List[DNSResponse] = []
                final_response = DNSResponse()
                print("QCOUNT", req.header.question_count)
                if req.header.question_count == 1:
                    sock.sendto(buf, FORWARD_SERVER)
                    while True:
                        resp, addr = sock.recvfrom(512)
                        if len(resp) != 0:
                            udp_socket.sendto(resp, source)
                            break
                        
                else:
                    for quest in req.questions:
                        request = DNSRequest()
                        request.header = req.header
                        request.header.question_count = 1
                        request.header.answer_count = 0
                        request.questions = [quest]
                        
                        request_bytes = request.to_bytes()
                        
                        print(request_bytes, request.header.authority_count, request.header.answer_count, request.header.question_count)
                        print(buf)
                        sock.sendto(request_bytes, FORWARD_SERVER)
                        while True:
                            resp, addr = sock.recvfrom(512)
                            if len(resp) != 0:
                                print("it entered", resp)
                                responses.append(DNSResponse.from_bytes(resp))
                                break
                    
                    final_response.header = req.header
                    final_response.questions = list(map(lambda x: x.questions[0], responses))
                    final_response.answers = list(map(lambda x: x.answers[0], responses))
                    final_response.header.answer_count = len(final_response.answers)
                    final_response.header.question_count = len(final_response.questions)
                    
                    print(final_response.header.answer_count, final_response.header.question_count)
                    for ans in final_response.answers:
                        print(f" {ans.name} {ans.type} len: {ans.length}")
                        for p in ans.data:
                            print(f"{p}", end=" ")
                            
                        print()

                    udp_socket.sendto(final_response.to_bytes(), source)
            else:
                header: Header = Header.from_bytes(buf[:12])
                header.is_reply = True
                header.response_code = 4
                header.answer_count = 1
                
                questions, _ = Question.from_bytes(buf, 12, header.question_count)
                answers: List[Answer] = []
                
                for question in questions:
                    answer: Answer = Answer()
                    answer.name = question.name
                    answer.data = int("8").to_bytes(1) * 4
                    answers.append(answer)
                    
                header.answer_count = len(answers)
                response = DNSResponse()
                response.header = header
                response.questions = questions
                response.answers = answers
                
                udp_socket.sendto(response.to_bytes(), source)
        except Exception as e:
            print(f"Error receiving data: {e}")
            # break
            raise


if __name__ == "__main__":
    main()
