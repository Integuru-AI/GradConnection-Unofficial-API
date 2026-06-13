from curl_cffi import requests


def run(headers, user_input):
    """Search for graduate jobs, internships, and other opportunities on SEEK Grad (GradConnection)."""
    base_url = BASE_URL

    # Build query parameters from user input
    params = {}

    job_type = user_input.get("job_type", "graduate-jobs")
    params["job_type"] = job_type

    disciplines = user_input.get("disciplines")
    if disciplines:
        params["disciplines"] = disciplines

    location = user_input.get("location")
    if location:
        params["location"] = location

    ordering = user_input.get("ordering", "-recent_job_created")
    params["ordering"] = ordering

    work_rights = user_input.get("work_rights")
    if work_rights:
        params["work_rights"] = work_rights

    diversity = user_input.get("diversity")
    if diversity:
        params["diversity"] = diversity

    limit = user_input.get("limit", 20)
    params["limit"] = limit

    offset = user_input.get("offset", 0)
    params["offset"] = offset

    # Remove internal/non-HTTP headers
    req_headers = {k: v for k, v in headers.items() if not k.startswith("__")}

    response = requests.get(
        f"{base_url}/api/campaignsearch/",
        params=params,
        headers=req_headers,
        impersonate="chrome131",
        timeout=30,
    )

    # Detect session expiry - the API returns 401/403 if JWT is invalid
    if response.status_code in (401, 403):
        return {"status_code": 401, "body": {"error": "Session expired"}}

    # Check for redirect to login page
    if response.status_code == 200 and "text/html" in response.headers.get("content-type", ""):
        return {"status_code": 401, "body": {"error": "Session expired - redirected to login"}}

    if response.status_code != 200:
        return {
            "status_code": response.status_code,
            "body": {"error": f"API returned status {response.status_code}"},
        }

    data = response.json()

    # Normalize the response - extract key fields for each listing
    results = []
    for group in data:
        campaigns = group.get("campaigns", [])
        org = group.get("customer_organization", {})
        for campaign in campaigns:
            results.append({
                "id": campaign.get("id"),
                "title": campaign.get("title"),
                "slug": campaign.get("slug"),
                "description": campaign.get("description"),
                "job_type": campaign.get("job_type"),
                "locations": campaign.get("locations", []),
                "disciplines": campaign.get("disciplines", []),
                "interval": campaign.get("interval"),
                "salary": campaign.get("salary"),
                "show_salary": campaign.get("show_salary"),
                "work_rights": campaign.get("work_rights", []),
                "remote_option": campaign.get("remote_option"),
                "accept_international": campaign.get("accept_international"),
                "target_url": campaign.get("target_url"),
                "organization": {
                    "id": org.get("id"),
                    "name": org.get("name"),
                    "slug": org.get("slug"),
                    "logo": org.get("logo"),
                },
                "earliest_closing_date": group.get("earliest_closing_date"),
            })

    return {"status_code": 200, "body": {"results": results, "count": len(results)}}
