# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
from itemadapter import ItemAdapter
import pandas as pd
from .utils import *
from scrapy import signals
import os

class IcmsPipeline:

    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        
        crawler.signals.connect(pipeline.spider_closed, signal=signals.spider_closed)
        return pipeline
    
    def process_item(self, item, spider):
        return item
    
    
    
    def spider_closed(self, spider):
        spidername = spider.name
        mode = spider.settings.get('SCRAPE_MODE', 'all').lower().replace('-', '_')
        
        # folder_path = r"C:\\Users\\dwman\\Downloads\\icms\\icms"
        folder_path = os.path.dirname(os.getcwd()) 

        for filename in os.listdir(f"{folder_path}/icms"):
            if filename.endswith(".csv") and spidername in filename:
                print(f'--------->processing {filename} file')
                filename_wo_ext = filename.replace('.csv','')
                df = pd.read_csv(f"{folder_path}/icms/{filename}")
                if 'Unnamed: 0' in df.columns:
                    df = df.drop(columns=['Unnamed: 0'])
                
                """
                1) clean_dataframe : Function
                Clean all cells in a DataFrame:
                - Ensure value is a string (leave non-strings as-is)
                - Fix common encoding issues (latin-1 -> utf-8 attempt)
                - Remove newlines, tabs, and other whitespace
                - Collapse multiple internal spaces to a single space
                - Strip leading/trailing whitespace
                

                2) validate_df : Function
                Validate a pandas DataFrame against a predefined Pandera schema.

                This helper selects one of three schemas (course, directory, or calendar)
                based on the ``kind`` argument and validates the input DataFrame against
                the corresponding column set and data types. The schemas are configured
                with ``strict=True`` to reject unexpected columns and ``coerce=True`` to
                attempt casting values to the required dtypes during validation.

                Raises
                ------
                pandera.errors.SchemaError
                    If the DataFrame does not conform to the selected schema
                    (e.g., wrong dtypes, missing/extra columns, or failed coercion).
                ValueError
                    If ``kind`` is not one of ``"course"``, ``"directory"``, or
                    ``"calendar"``.

                """

                cleaned_df = clean_dataframe(df)

                if 'directory' in filename:
                    cleaned_df = validate_df(cleaned_df,"directory")   
                elif 'course' in filename:
                    cleaned_df = validate_df(cleaned_df,"course")
                elif 'calender' in filename:
                    cleaned_df = validate_df(cleaned_df,"calender")
                cleaned_df.to_csv(f'{filename_wo_ext}_final.csv')

    def spider_closed(self, spider):
        spidername = spider.name
        mode = spider.settings.get('SCRAPE_MODE', 'all').lower().replace('-', '_')
        
        folder_path = os.path.dirname(os.getcwd())
        
        # Parse mode to get target types
        target_types = []
        if mode == 'course':
            target_types = ['course']
        elif mode == 'directory':
            target_types = ['directory']
        elif mode == 'calendar':
            target_types = ['calendar']  # Fixed typo: calender → calendar
        elif mode in ['course_directory', 'directory_course']:
            target_types = ['course', 'directory']
        elif mode in ['course_calendar', 'calendar_course']:
            target_types = ['course', 'calendar']
        elif mode in ['directory_calendar', 'calendar_directory']:
            target_types = ['directory', 'calendar']
        else:  # 'all'
            target_types = ['course', 'directory', 'calendar']
        
        print(f"🔍 Processing mode '{mode}' → targeting: {target_types}")
        # ✅ STEP 1: Delete existing _final.csv files matching mode
        deleted_files = []
        try:
            for filename in os.listdir(f"{folder_path}/icms"):
                if filename.endswith("_final.csv") and spidername in filename:
                    filename_lower = filename.lower()
                    matches_mode = any(target in filename_lower for target in target_types)
                    if matches_mode:
                        file_path = f"{folder_path}/icms/{filename}"
                        os.remove(file_path)
                        deleted_files.append(filename)
                        print(f"🗑️  Deleted existing: {filename}")
        except FileNotFoundError:
            print("📁 No existing _final.csv files found")
        
        # ✅ STEP 2: Process new CSVs
        for filename in os.listdir(f"{folder_path}/icms"):
            if filename.endswith(".csv") and spidername in filename:
                # Check if filename matches mode targets
                filename_lower = filename.lower()
                matches_mode = False
                for target in target_types:
                    if target in filename_lower:
                        matches_mode = True
                        break
                
                if matches_mode:
                    print(f'✅ -----> processing {filename} (matches mode: {mode})')
                    filename_wo_ext = filename.replace('.csv', '')
                    df = pd.read_csv(f"{folder_path}/icms/{filename}")
                    
                    # Drop ALL unnamed columns
                    df = df.loc[:, ~df.columns.str.contains('^Unnamed', na=False)]
                    
                    cleaned_df = clean_dataframe(df)
                    
                    if 'directory' in filename_lower:
                        print('Validating as directory...')
                        cleaned_df = validate_df(cleaned_df, "directory")
                    elif 'course' in filename_lower:
                        print('Validating as course...')
                        cleaned_df = validate_df(cleaned_df, "course")
                    elif 'calendar' in filename_lower:  # Fixed typo
                        print('Validating as calendar..')
                        cleaned_df = validate_df(cleaned_df, "calendar")
                    
                    cleaned_df.to_csv(f'{folder_path}/icms/{filename_wo_ext}_final.csv')
                    print(f'✅ Saved: {filename_wo_ext}_final.csv')
                else:
                    print(f'⏭️  Skipping {filename} (does not match mode: {mode})')




