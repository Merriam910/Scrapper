import asyncio
import aiohttp
import csv

SERP_API_KEY = "05198723ce6f0433b12833ed88d93c87460ccf443ce69af0c6ad41bb2341eafe"


async def get_serp_website(session, query):
    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google",
        "q": query,
        "api_key": SERP_API_KEY
    }

    try:
        async with session.get(url, params=params, timeout=20) as r:
            data = await r.json()

        # 1. Organic results
        organic = data.get("organic_results", [])
        if organic:
            return organic[0].get("link")

        # 2. Knowledge panel website
        kp = data.get("knowledge_graph", {})
        if "link" in kp:
            return kp["link"]

        # 3. Local pack website
        local_results = data.get("local_results", [])
        if local_results:
            if local_results[0].get("link"):
                return local_results[0]["link"]

    except Exception:
        return None

    return None


async def process_record(session, school, address):
    query = f"{school} {address} driving school"
    website = await get_serp_website(session, query)
    return [school, address, website or ""]


async def main(input_csv, output_csv):
    tasks = []
    async with aiohttp.ClientSession() as session:
        with open(input_csv, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader)  # skip header

            for row in reader:
                school = row[0].strip()
                address = row[1].strip()
                tasks.append(process_record(session, school, address))

        results = await asyncio.gather(*tasks)

    # Write output
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["School", "Address", "Website"])
        writer.writerows(results)


# Run the script
asyncio.run(main("input.csv", "websites.csv"))
