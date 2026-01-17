# **Football Data Extraction Pipeline**

This project is a comprehensive data extraction pipeline designed to fetch match and player statistics from 15 different football data sources. The goal is to collect this data, standardize it, and save it into a hierarchical CSV structure for loading into a data warehouse.

## **Project Structure**

/football-data-pipeline/  
├── /extractors/  
│   ├── \_\_init\_\_.py  
│   ├── api\_football.py  
│   ├── football\_data.py  
│   ├── footystats.py  
│   ├── soccerdata\_sources.py  (Handles 10 sources: FBref, ESPN, etc.)  
│   ├── statsbomb.py  
│   ├── thesportsdb.py  
│   └── understat.py  
├── config.py                (\<- ADD YOUR API KEYS HERE)  
├── data\_saver.py            (Handles saving files to CSV)  
├── main.py                  (\<- RUN THIS FILE)  
└── requirements.txt         (Project dependencies)

## **Setup & Installation**

1. **Create a virtual environment (Recommended):**  
   python \-m venv venv  
   source venv/bin/activate  \# On Windows: venv\\Scripts\\activate

2. **Install Dependencies:**  
   pip install \-r requirements.txt

3. Add API Keys:  
   Open config.py and fill in the placeholder API keys for each service you have access to.  
4. Run the Pipeline:  
   You can run the entire pipeline by executing main.py.  
   python main.py

   It is highly recommended to run one source at a time by commenting out others in main.py for testing.

## **Data Output Structure**

Data will be saved in the data\_output/ directory (it will be created if it doesn't exist) following the hierarchical structure you requested:

/data\_output/  
└── /{Source\_Name}/  
    └── /{Season}/  
        └── /{Competition\_Name}/  
            └── /Match\_{Match\_ID}/  
                ├── match\_stats.csv  
                ├── home\_player\_stats.csv  
                └── away\_player\_stats.csv  
