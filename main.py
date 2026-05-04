#============= Legacy CODE (VERSION 1.0.0) - RETAINED FOR REFERENCE & COMPARISON ===========

''''
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.datastructures import Address
from pydantic import BaseModel
from typing import Optional, List
import pandas as pd
from datetime import datetime
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from starlette.concurrency import run_in_threadpool

# 1.0 Loading CSV files into pandas DataFrames synchronously at startup.

#customers_df = pd.read_csv('tragerinc_customer_info.csv')
#energy_df = pd.read_csv('tragerinc_energy_usage.csv')
#tickets_df = pd.read_csv('tragerinc_support_tickets.csv')


# Using a multi-context manager to safely load all data sources and ensure file handles are released 
# immediately after loading, preventing resource leaks and improving startup performance.

try:
    with open('tragerinc_customer_info.csv', 'r') as f_cust, \
         open('tragerinc_energy_usage.csv', 'r') as f_energy, \
         open('tragerinc_support_tickets.csv', 'r') as f_tick:
        
        customers_df = pd.read_csv(f_cust)
        energy_df = pd.read_csv(f_energy)
        tickets_df = pd.read_csv(f_tick)

    print("Data successfully loaded and file handles released.")
    
except FileNotFoundError as e:
    print(f"Loading Error: Missing required data file - {e}")
except Exception as e:
    print(f"Unexpected error during file orchestration: {e}")


# 2. Define Pydantic models for data validation and serialization

# 2.1 Schema for customer profile data, ensuring strict type validation and API documentation.
class Customer(BaseModel):
    Customer_ID: str
    First_Name: str
    Last_Name: str
    Email: str
    Phone_Number: str
    Address: str
    Date_Joined: str
    Account_Status: str

# 2.2 Schema for energy usage data, ensuring strict type validation and API documentation.
class EnergyUsage(BaseModel):
    Customer_ID: str
    Date: str
    Usage_kWh: float
    Peak_Demand_kWh: float
    Total_Charge: float
    Energy_Type: str

# 2.3 Schema for support ticket data, ensuring strict type validation and API documentation.
class SupportTicket(BaseModel):
    Ticket_ID: str
    Customer_ID: str
    Issue_Type: str
    Ticket_Status: str
    Date_Opened: str
    Date_Closed: Optional[str] = None
    Resolution_Method: Optional[str] = None


# 3. API Route Definitions: Implements RESTful endpoints for customer profiles, energy analytics, and support ticket management using high-efficiency filtering.

# 3.1 Create FastAPI app instance
app = FastAPI(title="Trager Inc. Customer Service API", description="API for managing customer profiles, energy usage, and support tickets for Trager Inc.", version="1.0")

# 3.2 --- Base & Customer Information Endpoints ---

# 3.2.1 Define the root endpoint
@app.get("/")
def home_page():
    return "Welcome to Trager Inc. Home Page!"


# 3.2.2 Endpoint to get all customers
@app.get("/customers", response_model=List[Customer])
def get_all_customers():

    if customers_df is None or customers_df.empty:
        raise HTTPException(
            status_code=404, 
            detail="Customer repository not found or currently unavailable!"
        )

    # Convert to list of dicts
    all_customers = customers_df.to_dict(orient='records')

    return all_customers


# 3.2.3 Endpoint to get customer information by Customer ID
@app.get("/customer/{customer_id}", response_model=Customer)
#@app.get("/customers/{customer_id}")
def get_customer_info(customer_id: str):

    customer = customers_df[customers_df['Customer_ID'] == customer_id]

    if not customer.empty:
                
        row = customer.iloc[0].to_dict()

        return Customer(**row)
    else:
        #return "Customer not found"
        raise HTTPException(status_code=404, 
                            detail="Customer Recordnot found - Please check the Customer ID and try again.")
    
# 3.3 --- Energy Analytics & Consumption Metrics ---

# 3.3.1 Endpoint to get all energy usage records for a specific customer
@app.get('/energy_usage/{customer_id}', response_model=List[EnergyUsage])
def get_energy_usage_all_usage_records(customer_id: str):

    energy_usage = energy_df[energy_df['Customer_ID'] == customer_id]

    if not energy_usage.empty:
        energy_usage = energy_usage.sort_values(by='Date', ascending=False)
        usage_list = energy_usage.to_dict(orient='records')
        return usage_list
    
    else:
        raise HTTPException(status_code=404, 
                            detail="Energy Usage records not found for the specified Customer ID. " \
                            "Please check the Customer ID and try again.")
    

# 3.3.2 Endpoint to get the last 6 months of energy usage records for a specific customer
@app.get('/recent_energy_usage/{customer_id}', response_model=List[EnergyUsage])
def get_energy_usage_most_recent_6_months(customer_id: str, limit: int = Query(default=6,gt=0,le=100)):

    energy_usage = energy_df[energy_df['Customer_ID'] == customer_id]

    if not energy_usage.empty:
        recent_energy_usage = energy_usage.sort_values(by='Date', ascending=False).head(limit)
        recent_usage_list = recent_energy_usage.to_dict(orient='records')
        return recent_usage_list
        
    else:
        raise HTTPException(status_code=404, 
                            detail="Energy Usage records not found for the specified Customer ID. " \
                            "Please check the Customer ID and try again.")
    

# 3.3.3 Endpoint to get the most recent energy usage record for a specific customer
@app.get('/most_recent_energy_usage/{customer_id}', response_model=EnergyUsage)
def get_energy_usage_most_recent(customer_id: str):
    
    # Filter for the customer
    customer_rows = energy_df[energy_df['Customer_ID'] == customer_id]

    if customer_rows.empty:
        raise HTTPException(
            status_code=404, 
            detail="Energy Usage records not found for the specified Customer ID.")

    # Optimization: Instead of sort_values().head(), use idxmax()
    # idxmax() finds the index of the latest date in a single pass.
    latest_index = customer_rows['Date'].idxmax()
    
    
    return EnergyUsage(**customer_rows.loc[latest_index].to_dict())

# 3.4 --- Support Operations & Ticket Lifecycle Management ---

# 3.4.1 Endpoint to get all support tickets for a specific customer       
@app.get('/support_tickets/{customer_id}', response_model=List[SupportTicket])
def get_support_tickets_all(customer_id: str):

    tickets = tickets_df[tickets_df['Customer_ID'] == customer_id].copy()
    
    tickets = tickets.fillna(pd.NA).replace({pd.NA: None})


    if not tickets.empty:
        tickets_list = tickets.to_dict(orient='records')
        return tickets_list
    
    else:
        raise HTTPException(status_code=404, 
                            detail="Support Ticket records not found for the specified Customer ID. ")
    



# 3.4.2 Endpoint to get all open support tickets for a specific customer
@app.get('/support_tickets_open/{customer_id}', response_model=List[SupportTicket])
def get_support_tickets_open(customer_id: str):
    
    customer_tickets = tickets_df[tickets_df['Customer_ID'] == customer_id]

    #Filter for "Open" tickets (where Date_Closed OR Resolution_Method is Null)
    # .isna() finds the NaNs/nulls in your CSV

    mask = customer_tickets['Date_Closed'].isna() | \
           customer_tickets['Resolution_Method'].isna()
    
    open_tickets = customer_tickets[mask].copy()

    if open_tickets.empty:
        raise HTTPException(
            status_code=404, 
            detail="No open support tickets found for this customer.")

    
    open_tickets = open_tickets.fillna(pd.NA).replace({pd.NA: None})

    return open_tickets.to_dict(orient='records')


# 3.4.3 Endpoint to get all closed support tickets for a specific customer
@app.get('/support_tickets_closed/{customer_id}', response_model=List[SupportTicket])
def get_support_tickets_closed(customer_id: str):
    
    customer_tickets = tickets_df[tickets_df['Customer_ID'] == customer_id]

    #Filter for "Closed" tickets with .notna() - (where Date_Closed OR Resolution_Method is NOT Null)
    mask = customer_tickets['Date_Closed'].notna() & \
           customer_tickets['Resolution_Method'].notna()
    
    closed_tickets = customer_tickets[mask].copy()

    if closed_tickets.empty:
        raise HTTPException(
            status_code=404, 
            detail="No closed support tickets found for this customer.")


    return closed_tickets.to_dict(orient='records')

'''

#============== Parallel Execution and Vectorized Transformation CODE (VERSION 1.0.0) ==============
# ----- Core API Implementation: Implements asynchronous endpoints with background thread offloading 
# (via run_in_threadpool) for non-blocking Pandas operations and automated NaN-to-None 
# serialization safety.-----

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.datastructures import Address
from pydantic import BaseModel
from typing import Optional, List
import pandas as pd
from datetime import datetime
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from starlette.concurrency import run_in_threadpool


# 1.0 Parallelize I/O operations to reduce startup latency by reading CSVs concurrently. 

files = [
    'tragerinc_customer_info.csv', 
    'tragerinc_energy_usage.csv', 
    'tragerinc_support_tickets.csv']




#===================================================================================================
# 1.0.1 Use a thread pool to read files concurrently, reducing total loading time, especially for larger files.

with ThreadPoolExecutor() as executor:
    customers_df, energy_df, tickets_df = list(executor.map(pd.read_csv, files))
#===================================================================================================


'''
#===================================================================================================
# 1.0.2 Refactor data loading to use a context manager for better resource management and 
# error handling.

from contextlib import ExitStack

# Using ExitStack as a dynamic context manager to handle multiple file handles concurrently
with ExitStack() as stack:
    # Open all files and track handles for automatic cleanup
    file_handles = [stack.enter_context(open(f, 'r')) for f in files]
    
    # 1.0.1 Execute concurrent reads using the opened file handles
    with ThreadPoolExecutor() as executor:
        customers_df, energy_df, tickets_df = list(executor.map(pd.read_csv, file_handles))

print("Files loaded concurrently and handles safely closed.")

#===================================================================================================
'''

'''
#===================================================================================================
# 1.0.3 Refactor: Implement a robust data loading function with zero-tolerance error handling to 
# ensure the service remains operational even if data files are missing or corrupted.

from contextlib import ExitStack


def initialize_system_data(file_paths: List[str]) -> List[pd.DataFrame]:
    """
    MODERN DATA INITIALIZER: Greenfield approach to system startup.
    - Concurrency: Parallelizes CSV parsing to minimize blocking on startup.
    - ExitStack: Dynamically manages multiple file handles without nested 'with' blocks.
    - Zero-Tolerance: Returns empty DataFrames on failure to prevent system-wide crashes.
    """
    try:
        with ExitStack() as stack:
            # 1. Open all file handles safely using the context manager stack
            file_handles = [stack.enter_context(open(fp, 'r', encoding='utf-8')) for fp in file_paths]
            
            # 2. Concurrent I/O: Map the pandas read operation across the thread pool
            with ThreadPoolExecutor(max_workers=len(file_paths)) as executor:
                return list(executor.map(pd.read_csv, file_handles))

    except (FileNotFoundError, pd.errors.EmptyDataError) as e:
        print(f"Zero-Tolerance Alert: Recovery mode triggered due to: {e}")
        # Return empty DFs to allow the chatbot logic to stay alive
        return [pd.DataFrame() for _ in file_paths]
    except Exception as e:
        print(f"Unexpected Initialization Failure: {e}")
        return [pd.DataFrame() for _ in file_paths]

# Unpack directly into your target variables
customers_df, energy_df, tickets_df = initialize_system_data(files)

#===================================================================================================
'''

# 2. Define Pydantic models for data validation and serialization

# 2.1 Schema for customer profile data, ensuring strict type validation and API documentation.
class Customer(BaseModel):
    Customer_ID: str
    First_Name: str
    Last_Name: str
    Email: str
    Phone_Number: str
    Address: str
    Date_Joined: str
    Account_Status: str

# 2.2 Schema for energy usage data, ensuring strict type validation and API documentation.
class EnergyUsage(BaseModel):
    Customer_ID: str
    Date: str
    Usage_kWh: float
    Peak_Demand_kWh: float
    Total_Charge: float
    Energy_Type: str

# 2.3 Schema for support ticket data, ensuring strict type validation and API documentation.
class SupportTicket(BaseModel):
    Ticket_ID: str
    Customer_ID: str
    Issue_Type: str
    Ticket_Status: str
    Date_Opened: str
    Date_Closed: Optional[str] = None
    Resolution_Method: Optional[str] = None


# 3. API Route Definitions: Implements RESTful endpoints for customer profiles, energy analytics, 
# and support ticket management using high-efficiency filtering.

app = FastAPI(title="Trager Inc. Customer Service API", description="API for managing customer profiles, energy usage, and support tickets for Trager Inc.", version="1.0")

# 3.1    -----Data Transformation Utility: Sanitizes Pandas dataframes by converting 
# Null/NaN values to JSON-compliant None types to prevent serialization failures.-----
# Helper to safely clean Pandas NaNs for Pydantic

def clean_df(df: pd.DataFrame):
    return df.where(pd.notnull(df), None).to_dict(orient='records')


# 3.2 -----Asynchronous Service Endpoints:
# Logic offloads CPU-bound Pandas filtering to a background thread pool 
# to ensure the main event loop remains responsive under high concurrency.-----

'''
#====================================================================================================
# 3.2.1 -----Home Page Endpoint-----
@app.get("/")
async def home_page():
    return {"message": "Welcome to Trager Inc. Home Page!"}
#====================================================================================================
'''

#====================================================================================================
# 3.2.1 -----Home Page Endpoint with Time-Aware Greeting Logic-----
def get_time_aware_greeting() -> str:
    try:
        hour = datetime.now().hour
        if 5 <= hour < 12:
            return "Good morning"
        elif 12 <= hour < 18:
            return "Good afternoon"
        elif 18 <= hour < 22:
            return "Good evening"
        return "Hello" 
    except Exception:
        return "Hello"

def welcome_message_logic() -> str:
    
    greeting = get_time_aware_greeting()
    return (
        f"{greeting}! "
        f"Welcome to Trager Inc. Home Page!"
    )

@app.get("/")
def home_page():
    
    #return welcome_message_logic()

    try:
        final_output = welcome_message_logic()
        return final_output
    except:
        return "Hello! Welcome to Trager Inc. Support." 


#====================================================================================================
# 3.2.2 -----Customer Information Services-----

#3.2.2.1 -----Endpoint to retrieve all customers-----
@app.get("/customers", response_model=List[Customer])
async def get_all_customers():
    # run_in_threadpool prevents the API from freezing during heavy I/O/CPU tasks
    if customers_df is None or customers_df.empty:
        raise HTTPException(status_code=404, detail="Customer repository unavailable")
    
    data = await run_in_threadpool(clean_df, customers_df)
    return data

# 3.2.2.2 -----Endpoint to retrieve customer information by Customer ID-----
@app.get("/customer/{customer_id}", response_model=Customer)
async def get_customer_info(customer_id: str):
    # Filter using loc for speed
    customer = customers_df.loc[customers_df['Customer_ID'] == customer_id]
    
    if customer.empty:
        raise HTTPException(status_code=404, detail="Customer record not found")
    
    # Use to_dict('records')[0] safely
    row = await run_in_threadpool(lambda: customer.iloc[0].to_dict())
    # Replace NaNs with None to satisfy Pydantic
    clean_row = {k: (v if pd.notnull(v) else None) for k, v in row.items()}
    return clean_row

# 3.2.3 -----Energy Analytics & Consumption Metrics -----

# 3.2.3.1 -----Endpoint to retrieve all energy usage records for a specific customer-----
@app.get('/energy_usage/{customer_id}', response_model=List[EnergyUsage])
async def get_energy_usage_all(customer_id: str):
    usage = energy_df.loc[energy_df['Customer_ID'] == customer_id]
    
    if usage.empty:
        raise HTTPException(status_code=404, detail="No energy records found")

    processed = await run_in_threadpool(lambda: clean_df(usage.sort_values(by='Date', ascending=False)))
    return processed


# 3.2.3.2 -----Endpoint to retrieve the last 6 months of energy usage records for a specific customer-----
@app.get('/most_recent_energy_usage/{customer_id}', response_model=EnergyUsage)
async def get_energy_usage_most_recent(customer_id: str):
    rows = energy_df.loc[energy_df['Customer_ID'] == customer_id]
    
    if rows.empty:
        raise HTTPException(status_code=404, detail="No records found")

    # idxmax is highly efficient for finding the single latest entry
    idx = await run_in_threadpool(lambda: rows['Date'].idxmax())
    latest = rows.loc[idx].to_dict()
    return {k: (v if pd.notnull(v) else None) for k, v in latest.items()}

# 3.2.4 -----Support Operations & Ticket Management -----

# 3.2.4.1 -----Endpoint to retrieve all support tickets for a specific customer-----
@app.get('/support_tickets/{customer_id}', response_model=List[SupportTicket])
async def get_support_tickets_all(customer_id: str):
    tickets = tickets_df.loc[tickets_df['Customer_ID'] == customer_id]
    
    if tickets.empty:
        raise HTTPException(status_code=404, detail="No tickets found")

    return await run_in_threadpool(clean_df, tickets)

# 3.2.4.2 -----Endpoint to retrieve all open support tickets for a specific customer-----
@app.get('/support_tickets_open/{customer_id}', response_model=List[SupportTicket])
async def get_support_tickets_open(customer_id: str):
    cust_tickets = tickets_df.loc[tickets_df['Customer_ID'] == customer_id]
    
    # Vectorized mask is faster than manual loops
    mask = cust_tickets['Date_Closed'].isna() | cust_tickets['Resolution_Method'].isna()
    open_tickets = cust_tickets[mask]

    if open_tickets.empty:
        raise HTTPException(status_code=404, detail="No open tickets found")

    return await run_in_threadpool(clean_df, open_tickets)

# 3.2.4.3 -----Endpoint to retrieve all closed support tickets for a specific customer-----
@app.get('/support_tickets_closed/{customer_id}', response_model=List[SupportTicket])
async def get_support_tickets_closed(customer_id: str):
    cust_tickets = tickets_df.loc[tickets_df['Customer_ID'] == customer_id]
    
    mask = cust_tickets['Date_Closed'].notna() & cust_tickets['Resolution_Method'].notna()
    closed_tickets = cust_tickets[mask]

    if closed_tickets.empty:
        raise HTTPException(status_code=404, detail="No closed tickets found")

    return await run_in_threadpool(clean_df, closed_tickets)
