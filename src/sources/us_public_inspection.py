"""Federal Register Public Inspection(게재 예정) 중 BIS 문서를 수집한다.

정식 게재 전에 미리 공개되는 문서다. id는 정식 게재 문서와 같은 `us:<document_number>`를
쓰므로, 여기서 먼저 알린 문서는 나중에 us_commerce 소스에서 중복 알림이 가지 않는다.
(기관 필터 파라미터가 이 API에서는 무시되어 응답에서 직접 거른다.)
"""
import json
import urllib.request

API = "https://www.federalregister.gov/api/v1/public-inspection-documents/current.json"
AGENCY_SLUGS = {"industry-and-security-bureau"}


def fetch():
    req = urllib.request.Request(API, headers={"User-Agent": "notice-watcher/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return [
        {
            "id": f"us:{d['document_number']}",
            "source": "US Commerce (BIS) Public Inspection",
            "title": d["title"],
            "type": f"{d.get('type') or '게재 예정'} (예정, {d.get('filing_type')})",
            "date": d["publication_date"],
            "url": d["html_url"],
            "summary": d.get("excerpts") or "",
        }
        for d in data["results"]
        if AGENCY_SLUGS & {a.get("slug") for a in d.get("agencies", [])}
    ]
