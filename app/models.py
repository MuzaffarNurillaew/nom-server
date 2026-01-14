from typing import List, Tuple


A = 1
CNAME = 5

class Header:
    def __init__(self):
        self.id = 0
        self.is_reply = True
        self.operation_code = 0
        self.authoritativa_answer = False
        self.truncation = False
        self.recursion_desired = False
        self.recursion_available = False
        self.reserved = 0
        self.response_code = 0
        self.question_count = 0
        self.answer_count = 0
        self.authority_count = 0
        self.additional_count = 0
        
        self.domain = ""

    @staticmethod
    def from_bytes(buf: bytes) -> Header:
        if len(buf) != 12:
            raise ValueError("invalid header signature")
        res = Header()

        # bits: 0-16
        res.id = Header.get_number_from_2_bytes(buf[0], buf[1])
        
        # bits: 17-24 1|1111|1|1|1
        res.is_reply = bool(buf[2] >> 7)
        res.operation_code = buf[2] >> 3 & 0b1111
        res.authoritativa_answer = bool(buf[2] >> 2 & 0b1)
        res.truncation = buf[2] >> bool(1 & 0b1)
        res.recursion_desired = bool(buf[2] & 0b1)

        # bits: 25-30 1|111|1111
        p4 = buf[3]
        res.recursion_available = bool(p4 >> 7)
        res.reserved =  p4 >> 4 & 0b111
        res.response_code = p4 & 0b1111

        res.question_count = Header.get_number_from_2_bytes(buf[4], buf[5])
        res.answer_count = Header.get_number_from_2_bytes(buf[6], buf[7])
        res.authority_count = Header.get_number_from_2_bytes(buf[8], buf[9])
        res.additional_count = Header.get_number_from_2_bytes(buf[10], buf[11])

        return res

    @staticmethod
    def get_number_from_2_bytes(b1: int, b2: int) -> int:
        return b1 << 8 | b2
        
    def to_bytes(self) -> bytes:
        current_bit_shift = 96

        current_bit_shift -= 16
        id = self.id << current_bit_shift

        current_bit_shift -= 1
        is_reply = self.is_reply << current_bit_shift
        
        current_bit_shift -= 4
        operation_code = self.operation_code << current_bit_shift

        current_bit_shift -= 1
        authoritativa_answer = self.authoritativa_answer << current_bit_shift

        current_bit_shift -= 1
        truncation = self.truncation << current_bit_shift

        current_bit_shift -= 1
        recursion_desired = self.recursion_desired << current_bit_shift

        current_bit_shift -= 1
        recursion_available = self.recursion_available << current_bit_shift

        current_bit_shift -= 3
        reserved = self.reserved << current_bit_shift

        current_bit_shift -= 4
        response_code = self.response_code << current_bit_shift

        current_bit_shift -= 16
        question_count = self.question_count << current_bit_shift

        current_bit_shift -= 16
        answer_count = self.answer_count << current_bit_shift

        current_bit_shift -= 16
        authority_count = self.authority_count << current_bit_shift

        current_bit_shift -= 16
        additional_count = self.additional_count << current_bit_shift

        res = id | is_reply | operation_code | authoritativa_answer | truncation | recursion_desired | recursion_available | reserved | response_code | question_count | answer_count | authority_count | additional_count

        return res.to_bytes(12, byteorder="big")
    
class Question:
    def __init__(self, name: str, type: int, q_class: int):
        self.name = name
        self.type = type
        self.question_class = q_class

    @staticmethod
    def from_bytes(buf: bytes, index: int) -> List[Question]:
        questions: List[Question] = []
        # g.mu.uz
        # 1g2mu2uz00101
        while index < len(buf):
            question, next_index = Question.parse_single_question(buf, index)
            questions.append(question)
            index = next_index

        
        return questions

    @staticmethod
    def parse_single_question(buf: bytes, start_index: int) -> Tuple[Question, int]:
        curr_len = buf[start_index]
        print(curr_len)
        curr_i = start_index
        domain = ""
        
        while curr_len != 0:
            if curr_i != start_index:
                domain += "."
                
            domain += "".join(list(map(chr, buf[curr_i+1:curr_i+curr_len+1])))
            
            curr_i = curr_i + curr_len + 1
            curr_len = buf[curr_i]
            
            if curr_len == 0xc0:
                curr_i += 1
                q, _ = Question.parse_single_question(buf, buf[curr_i])
                domain += "." + q.name
                break

        
        type = int.from_bytes(buf[curr_i + 1:curr_i + 3])
        q_class = int.from_bytes(buf[curr_i + 3:curr_i + 5])
        
        return Question(domain, type, q_class), curr_i + 5
        
    def to_bytes(self) -> bytes:
        res = bytes()

        res += encode_domain_parts(self.name)
        
        res += self.type.to_bytes(2, byteorder="big")
        res += self.question_class.to_bytes(2, byteorder="big")

        return res
    
    def __str__(self):
        return f"NAME: {self.name} QCLASS: {self.question_class} QTYPE: {self.type}"

def encode_domain_parts(domain: str) -> bytes:
    res = bytes()
    domain_parts = domain.split(".")
    for part in domain_parts:
        l = len(part)
        res += l.to_bytes(1, byteorder="big") + part.encode()

    zero = 0
    res += zero.to_bytes(1, byteorder="big")
    
    return res
    
class Answer:
    def __init__(self):
        self.name = ""
        self.type = A
        self.answer_class = 1
        self.ttl = 60
        self.length = 4
        self.data = ""

    def to_bytes(self) -> bytes:
        res = bytes()

        res += encode_domain_parts(self.name)
        res += self.type.to_bytes(2, byteorder="big")
        res += self.answer_class.to_bytes(2)
        res += self.ttl.to_bytes(4)
        splitted_data = self.data.split(".")

        res += len(splitted_data).to_bytes(2)
        
        for part in splitted_data:
            res += int(part).to_bytes(1)

        return res