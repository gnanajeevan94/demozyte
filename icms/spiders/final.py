import re
import io
import json
import scrapy
import requests
import pdfplumber
import pandas as pd
from ..utils import *
from parsel import Selector


class ICCMSSpiderMixed(scrapy.Spider):
    name = "lfcc"
    institution_id = 999999

    # =========================
    # COURSE CONFIG
    # =========================
    course_url = "https://www.iccms.edu/DesktopModules/ICC_Live_Class_Schedule/api/Main/getCourses"
    course_payload = json.dumps({
        "term": "202620",
        "subject": "%",
        "courseNum": "%",
        "courseName": "ELT 1143",
        "useName": False,
        "monday": False,
        "tuesday": False,
        "wednesday": False,
        "thursday": False,
        "friday": False,
        "saturday": False,
        "sunday": False,
        "morning": False,
        "afternoon": False,
        "evening": False,
        "online": False
        })
    course_headers =     {
        'accept': '*/*',
        'accept-language': 'en-US,en;q=0.9,ta;q=0.8',
        'content-type': 'application/json',
        'moduleid': '1774',
        'origin': 'https://www.iccms.edu',
        'priority': 'u=1, i',
        'referer': 'https://www.iccms.edu/CourseSchedule?portalid=0?portalid=0',
        'requestverificationtoken': 'u7pO1I0xzRph0TiS_lg2eidT4Kq3znEkkAw0Vh6KzaVPNHgjyqU-wvb3w4bAPZm6nseJSw2',
        'sec-ch-ua': '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'tabid': '483',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
        'x-requested-with': 'XMLHttpRequest',
        # 'Cookie': 'dnn_IsMobile=False; language=en-US; .ASPXANONYMOUS=OAfSm9dgHGR50jGtI1qLmIQWf9B9Haq6C9ZYzcZTJyCnPv9wUhqjgwGKhZRFV3dSG1aT-Qkw9jFX_8qOAC_Cy4HjoGJU4jdMZkTSVnxhplXJTogw0; __RequestVerificationToken=SykNxXf_ygyddRNsHkFjCSd6-3q3_0HwkCxWn3PdeHnNlQAR8PKjxKy1hFnbIAGjv3e1_A2; authentication.status.0=2998204C7DFE1752E1F40D8551F7157C906D97AB00D8552924D4F64F08A1AD1B4572DBC5AE8E449B08E9A0969EC8ADB37DE0FE74649CD8A1294EF23E1D942DA245D2480B50B304EA0F6D8488E13169C1409C3139A6F6F80C0A5E86470008E3EB34C0E3EC0B4F794F6F6802D31FAD62C91CE1832AED896820C4579268; DNNReturnTo=/CourseSchedule?portalid=0?portalid=0; dnn_IsMobile=False; language=en-US'
        }



    # =========================
    # DIRECTORY CONFIG
    # =========================
    directory_api_url = (
        ""
    )
    directory_source_url = "https://www.lincoln.edu/directory/index.html"
    directory_headers = {
        "accept": "*/*",
        "x-requested-with": "XMLHttpRequest",
    }

    # =========================
    # CALENDAR CONFIG
    # =========================
    calendar_url = "https://laurelridge.edu/academic-information/"
    calender_headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'en-US,en;q=0.9,ta;q=0.8',
        'sec-ch-ua': '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    }

    # =========================
    # START REQUESTS
    # =========================
    def start_requests(self):
        mode = self.settings.get('SCRAPE_MODE', 'all').lower().replace('-', '_')
        
        # =========================
        # Single functions
        # =========================
        if mode == 'course':
            yield scrapy.Request(url=self.course_url,method='POST',headers=self.course_headers,body=self.course_payload, callback=self.parse_course, dont_filter=True)
        elif mode == 'directory':
            self.parse_directory(self.directory_source_url)  # Direct call (requests)
        elif mode == 'calendar':
            self.parse_calendar(self.calendar_url)

        # =========================
        # Two combinations (ORDER INDEPENDENT)
        # =========================
        elif mode in ['course_directory', 'directory_course']:
            yield scrapy.Request(url=self.course_url,method='POST',headers=self.course_headers,body=self.course_payload, callback=self.parse_course, dont_filter=True)
            self.parse_directory(self.directory_source_url)
        elif mode in ['course_calendar', 'calendar_course']:
            self.parse_calendar(self.calendar_url)
            yield scrapy.Request(url=self.course_url,method='POST',headers=self.course_headers,body=self.course_payload, callback=self.parse_course, dont_filter=True)
        elif mode in ['directory_calendar', 'calendar_directory']:
            self.parse_directory(self.directory_source_url)
            self.parse_calendar(self.calendar_url)

        # =========================
        #  All three (default)
        # =========================
        else:
            yield scrapy.Request(url=self.course_url,method='POST',headers=self.course_headers,body=self.course_payload, callback=self.parse_course, dont_filter=True)
            self.parse_directory(self.directory_source_url)
            self.parse_calendar(self.calendar_url)

    # =========================
    # PARSE COURSE
    # =========================
    def parse_course(self,response):
        """
        Parse course data using Scrapy response.

        Must output columns:

        - "Cengage Master Institution ID" : int
        - "Source URL"                    : str
        - "Course Name"                   : str
        - "Course Description"            : str
        - "Class Number"                  : str
        - "Section"                       : str
        - "Instructor"                    : str
        - "Enrollment"                    : int
        - "Course Date"                   : str
        - "Location"                      : str
        - "Textbook/Course Materials"     : str
        """
        rows = []
        json_data = json.loads(response.text) #load json response
        blocks = json_data['fulton']
        for block in blocks:
            rows.append({
                "Cengage Master Institution ID": self.institution_id,
                "Source URL": response.url,
                "Course Name": block.get("title", "").strip(),
                "Course Description": block.get("crsdesc","").strip(),
                "Class Number": block.get("course","").strip(),
                "Section": block.get("section", ""),
                "Instructor": block.get("instructor","").strip(),
                "Enrollment": 0,
                "Course Date": block.get("ptermstart","").strip(),
                "Location": "",
                "Textbook/Course Materials": "",
            })
        course_df = pd.DataFrame(rows) #load to dataframe
        save_df(course_df,    self.name, "course") #save dataframe to csv

    # =========================
    # PARSE DIRECTORY
    # =========================
    def parse_directory(self, directory_source_url):
        pass
        """
        Parse directory using Scrapy response.

        Must output columns:

        - "Cengage Master Institution ID" : int
        - "Source URL"                    : str
        - "Name"                          : str
        - "Title"                         : str
        - "Email"                         : str
        - "Phone Number"                  : str
        """


    # =========================
    # PARSE CALENDAR
    # =========================
    def parse_calendar(self):
        """
        Parse calendar using Scrapy response.

        Must output columns:

        - "Cengage Master Institution ID" : int
        - "Source URL"                    : str
        - "Term Name"                     : str
        - "Term Date"                     : str
        - "Term Date Description"         : str
        """
        rows = []
        calender_response = requests.request("GET",self.calendar_url, headers=self.calender_headers)
        response = Selector(text=calender_response.text)
        main_blocks = response.xpath('//h3[contains(text(),"Academic Calendar")]')
        for main_block in main_blocks:
            blocks = response.xpath('//h3[contains(text(),"Academic Calendar")]/following-sibling::div//table/tbody/tr')
            for block in blocks:
                rows.append({
                    "Cengage Master Institution ID": self.institution_id,
                    "Source URL": self.calendar_url,
                    "Term Name": main_block.xpath('.//text()').get().strip(),
                    "Term Date": block.xpath('.//td[4]/text()').get().strip(),
                    "Term Date Description": block.xpath('.//td[3]//text()').get().strip(),
                })
        calendar_df = pd.DataFrame(rows) #load to dataframe
        save_df(calendar_df,  self.name, "calendar") #save dataframe to csv