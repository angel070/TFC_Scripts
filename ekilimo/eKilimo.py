import pandas as pd
import json
import re
import os
from dotenv import load_dotenv
import requests
from requests.auth import HTTPBasicAuth

load_dotenv()


token = os.getenv("TOKEN")
URL = os.getenv("URL")

transporters = {
    "LUSUNGU": "3f7eefca-3e29-11f0-8ea2-051127d1cd34",
    "FMW": "048e16b9-3e28-11f0-8ea2-3b7d729ed3cb",
    "3G": "33f5a1ee-6639-11f0-ad43-51f5884856fa",
    "NORTHMEID": "52873395-c8a0-11f0-a596-751bd3f7e111",
    "PRAYELLA": "6de7537f-fc38-11f0-b4f9-c3a3c5dbee4e",
    "NSANTUWI": "de3ce0dc-ffaa-11f0-84aa-5f5a04043bab",
}

def read_and_convert_to_json(file_path):
    """
    Reads a CSV or Excel file and converts its data into a list of JSON objects
    based on a predefined structure, with dynamic handling for 'attributes'.

    For Excel files, the sheet name is used as the 'namespace'.
    For CSV files, the filename (without extension) is used as the 'namespace'.

    Args:
        file_path (str): The path to the CSV or Excel file.

    Returns:
        list: A list of dictionaries, where each dictionary represents a JSON object
              derived from a row in the input file. Returns an empty list if the
              file cannot be read, is empty, or has an unsupported format.
    """
    all_json_data = []
    file_extension = os.path.splitext(file_path)[1].lower()

    index = 0

    try:
        
        xls = pd.ExcelFile(file_path)
        emptyConsecutiveRows = 0
        dtype_mapping = {
            'cardNumber': str,
            'phone': str,
        }

        for sheet_name in xls.sheet_names:
            df = xls.parse(sheet_name, dtype=dtype_mapping)
            namespace_value = sheet_name


            for index, row in df.iterrows():
                if is_row_effectively_empty(row):
                    emptyConsecutiveRows += 1
                    continue
                else:
                    emptyConsecutiveRows = 0

                if emptyConsecutiveRows >= 3:
                    break


                index = index
                json_obj = create_json_from_row(row, namespace_value)
                print("\n =================================================================================================================================== =====================================================\n ")
                print("Send data row number ", index+2, " to DataStore for sheet ", "with request ", json_obj," \n")
                try:
                    response = sendData(get_url(namespace=namespace_value), json_obj)
                    # print("Response Status Code: ", response.status_code)
                    jsonResponse = response.json()

                    # while(str(jsonResponse.get("statusCode", "")) == "24001") and str(jsonResponse.get("description", "")).lower().find("already exist") != -1:
                    #     alterData(json_obj, namespace_value, jsonResponse.get("description", ""))
                    #     print("Resending altered data row number ", index+2, " to DataStore for sheet ", namespace_value, " with request ", json_obj," \n")
                    #     response = sendData(get_url(namespace=namespace_value), json_obj)
                    #     jsonResponse = response.json()

                    print("Sent data: ", jsonResponse)

                    all_json_data.append(jsonResponse)
                except Exception as e:
                    print("Failed to send data row number ", index+2, " to DataStore for sheet ", namespace_value, " with error: ", e)
            
            print("Finished sheet ", namespace_value, "===================================================================================================================================================================================================\n")

    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found.")
        return []
    except pd.errors.EmptyDataError:
        print(f"Error: The file '{file_path}' is empty.")
        return []
    except Exception as e:
        print(f"An unexpected error occurred while processing '{file_path}': {e}")
        return []

    return all_json_data


def get_url(namespace):
    return f'{URL}{namespace}'


def is_row_effectively_empty(row_series):
    """
    Checks if a pandas Series (representing a row) contains no meaningful data.
    Considers NaN, None, empty strings, and whitespace-only strings as "empty".
    """
    if row_series.empty:
        return True
    if row_series.isnull().all():
        return True

    for value in row_series:
        if pd.notna(value):
            if isinstance(value, str):
                if value.strip() != "":
                    return False
            else:
                return False 
    return True


def sendData(url, json_data):
    headers = {
        'Content-type': 'application/json',
        'Authorization': 'Bearer ' + token
    }
    response = requests.post(f"{url}", json=json_data, headers=headers)

    return response

def alterData(json_data, namespace, message=""):
    if namespace == 'driver':
        json_data['licence'] = str(json_data['licence']).strip(' \t\n\r')+"."
    if namespace == 'vehicle':
        vehicles = json_data['vehicles']
        altered_vehicles = []
        for vehicle in vehicles:
            if "card number already exist" in message:
                vehicle['cardNumber'] = str(vehicle['cardNumber']).strip('\t\n\r')+"."
            if "plate number already exist" in message:
                vehicle['plateNumber'] = str(vehicle['plateNumber']).strip('\t\n\r')+"."
            altered_vehicles.append(vehicle)
        json_data['vehicles'] = altered_vehicles
    return   json_data


def create_json_from_row(row_data, namespace_value):
    """
    Constructs a single JSON object from a pandas DataFrame row based on the
    specified nested structure, with dynamic handling for 'attributes'.
    """
    def get_val(col_name, default=""):
        val = row_data.get(col_name)
        return val if pd.notna(val) else default

    transporter=str(get_val("transporter")).strip(' \t\n\r')
    
    if namespace_value == 'driver':
        phoneNumber = str(get_val("phone")).strip(' \t\n\r')
        json_object = {
            "transporterUid": transporters[transporter],
            "name":  str(get_val("name")).strip(' \t\n\r'),
            "gender": str(get_val("gender")).strip(' \t\n\r'),
            "phone": phoneNumber if phoneNumber.startswith('0') else f'0{phoneNumber}',
            "licence": str(get_val("licence")).strip(' \t\n\r')
        }
    else:
        json_object = {
            "transporterUid": transporters[transporter],
            "vehicles": [
                {
                    "vehicleType": str(get_val("vehicleType")).strip(' \t\n\r'),
                    "plateNumber": str(get_val("plateNumber")).strip(' \t\n\r'),
                    "cardNumber": str(get_val("cardNumber")).strip(' \t\n\r'),
                    "currentOwner": str(get_val("owner")).strip(' \t\n\r'),
                }
            ]
        }  

    return json_object



filePath = "ekilimo.xlsx"


read_and_convert_to_json(filePath)