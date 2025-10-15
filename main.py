import argparse
import csv
import json
import time
from pathlib import Path
from openai import OpenAI

API_KEY = ""  # OpenAi api key
INPUT_FILE = "domains_list.csv"  # file name with websites
OUTPUT_FILE = "companies_data_output.jsonl" # output


MODEL = "gpt-4.1-mini"   # cheaper model - its enough for 1 query - 1 website
BATCH_DELAY = 1          # delay for the query efficient

client = OpenAI(api_key=API_KEY)

def extract_json(text: str):
    """Create JSONa from the string"""
    try:
        return json.loads(text)
    except:
        import re
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except:
                return None
    return None


def query_domain(domain: str):
    """Using OpenAI with web-search to find company data like emails, phones etc."""


    prompt =  f"""
    Provide the company data for the domain {domain}.

    Respond only with pure JSON, without comments, without ```.
    
    Format:
    {{
      "domain": "the domain you are analyzing, always include it",
      "company_name": "official company name, exactly as written on the website (not a brand slogan)",
      "address": "full physical address of the company (street, city, postal code, country)",
      "email": "official contact email (from contact page, imprint, or footer). If multiple, choose the main one",
      "phone": "main company phone number, format it exactly as on the website",
      "vat_id": "VAT ID number (Umsatzsteuer-ID), only if explicitly listed",
      "officers": [
        {{
          "first_name": "first name of the company owner/director",
          "last_name": "last name of the company owner/director",
          "role": "role in the company (e.g., Geschäftsführer, Inhaber, CEO)"
        }}
      ]
    }}
    
    If no data - set null.
    """

    try:
        response = client.responses.create(
            model=MODEL,
            input=[{"role": "user", "content": prompt}],
            tools=[{"type": "web_search"}],
        )

        content = response.output_text.strip()

        data = extract_json(content)
        if data:
            return data
        else:
            return {"domain": domain, "error": "Error with parsing json"}

    except Exception as e:
        return {"domain": domain, "error": str(e)}



def main():
    input_path = Path(INPUT_FILE)
    output_path = Path(OUTPUT_FILE)

    with input_path.open(newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        # Testing domains
        # domains = [
        #         'bydziubeka.pl',
        #         'babykochs.de',
        #         'brb-lagertechnik.de',
        #         'angelcenter-soest.de']

        domains = [row["domain"].strip() for row in reader if row["domain"].strip()]

    with output_path.open("a", encoding="utf-8") as f:
        for domain in domains:
            print(f"Log - loading data for: {domain}")
            result = query_domain(domain)
            f.write(json.dumps(result, ensure_ascii=False) + "\n")
            time.sleep(BATCH_DELAY)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract company data from a list of domains using OpenAI.")
    parser.add_argument("--input", type=str, default="domains_list.csv", help="Input CSV file with domain list")
    parser.add_argument("--output", type=str, default="companies_data_output.jsonl", help="Output JSONL file")
    args = parser.parse_args()

    main()
