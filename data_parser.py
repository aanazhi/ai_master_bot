import requests
from bs4 import BeautifulSoup
import re
import io
import PyPDF2

class DataParser:
    def __init__(self):
        self.programs = {
            'ai': {
                'url': 'https://abit.itmo.ru/program/master/ai',
                'plan_url': 'https://api.itmo.su/constructor-ep/api/v1/static/programs/10033/plan/abit/pdf',
                'pdf_file': 'pdf/AI.pdf'
            },
            'ai_product': {
                'url': 'https://abit.itmo.ru/program/master/ai_product',
                'plan_url': 'https://api.itmo.su/constructor-ep/api/v1/static/programs/10130/plan/abit/pdf',
                'pdf_file': 'pdf/Product.pdf'
            }
        }
        self.parse_all_data()
    
    def parse_program_info(self, url):
        try:
            response = requests.get(url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            data = {
                'title': soup.find('h1', class_='Information_information__header__fab3I').text.strip(),
                'features': [f.text.strip() for f in soup.find_all('div', class_='Information_card__text__txwcx')],
                'directions': [d.text.strip() for d in soup.find_all('h5', class_='Directions_table__name__CklG5')],
                'description': soup.find('span', class_='AboutProgram_aboutProgram__description__Bf9LA').text.strip(),
                'career': soup.find('h2', id='careers').find_next('h5').text.strip(),
                'partners': [img['src'] for img in soup.find('h2', id='partners').find_next_siblings('img', class_='Partners_partners__icon__13H0n')]
            }
            
            return data
        except Exception as e:
            print(f"Error parsing {url}: {e}")
            return None
    
    def parse_curriculum(self, pdf_url):
        try:
            response = requests.get(pdf_url)
            pdf_file = io.BytesIO(response.content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            courses = {
                'compulsory': [],
                'electives': []
            }
            current_section = None
            
            for line in text.split('\n'):
                line = line.strip()
                if not line:
                    continue
                    
                if 'Обязательные дисциплины' in line:
                    current_section = 'compulsory'
                elif 'Дисциплины по выбору' in line or 'Пул выборных дисциплин' in line:
                    current_section = 'electives'
                elif current_section and len(line.split()) > 2:
                    course = re.sub(r'^\d+\s*\|?\s*', '', line)
                    course = re.sub(r'\|\s*\d+\s*\|\s*\d+\s*$', '', course)
                    course = course.strip()
                    if course and course not in courses[current_section]:
                        courses[current_section].append(course)
            
            return courses
        except Exception as e:
            print(f"Error parsing PDF {pdf_url}: {e}")
            return {'compulsory': [], 'electives': []}
    
    def parse_all_data(self):
        for program, data in self.programs.items():
            program_info = self.parse_program_info(data['url'])
            if program_info:
                self.programs[program].update(program_info)
            
            curriculum = self.parse_curriculum(data['plan_url'])
            self.programs[program]['curriculum'] = curriculum