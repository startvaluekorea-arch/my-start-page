import os
import requests
import re
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
from typing import Dict, List

from datetime import datetime, timedelta

# .env 파일 로드
load_dotenv()

app = FastAPI()

# 정적 파일 및 템플릿 설정
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Mock 데이터 (API 키가 없을 때 사용)
MOCK_WEATHER = {
    "city": "Cheongju",
    "temp": 15.0,
    "description": "맑음",
    "icon": "☀️",
    "forecast": [
        {"day": "내일", "min": 10, "max": 20, "sky": "1", "pty": "0"},
        {"day": "모레", "min": 12, "max": 22, "sky": "3", "pty": "0"}
    ]
}

MOCK_NEWS = [
    {"title": "대시보드 업그레이드 소식", "url": "#", "source": "AI Daily"},
    {"title": "기상청 API 전환 완료", "url": "#", "source": "Tech News"}
]

# 오늘의 명언 데이터
QUOTES = [
    {"text": "어제보다 나은 내일은 오늘의 노력에서 시작된다.", "author": "익명"},
    {"text": "가장 큰 위험은 위험을 감수하지 않는 것이다.", "author": "마크 저커버그"},
    {"text": "성공은 최종적인 것이 아니며, 실패는 치명적인 것이 아니다. 중요한 것은 계속해서 나아가는 용기다.", "author": "윈스턴 처칠"},
    {"text": "단순한 것이 가장 세련된 것이다.", "author": "레오나르도 다 빈치"},
    {"text": "꿈을 가질 수 있다면, 실현할 수도 있다.", "author": "월트 디즈니"},
    {"text": "열정 없이 사느니 차라리 죽는 게 낫다.", "author": "커트 코베인"},
    {"text": "내일은 내일의 태양이 뜬다.", "author": "마거릿 미첼"},
    {"text": "작은 기회로부터 종종 위대한 업적이 시작된다.", "author": "데모스테네스"}
]

def get_kma_base_time():
    """
    기상청 단기예보 발표 시각 계산 (02, 05, 08, 11, 14, 17, 20, 23)
    """
    now = datetime.now()
    # 기상청 데이터는 발표 후 약 10분 뒤에 안정적으로 제공됨
    available_times = [2, 5, 8, 11, 14, 17, 20, 23]
    
    current_hour = now.hour
    current_minute = now.minute
    
    # 현재 시간보다 이전인 가장 최근 발표 시각 찾기
    base_time = "2300"
    base_date = (now - timedelta(days=1)).strftime("%Y%m%d")
    
    for t in reversed(available_times):
        if current_hour > t or (current_hour == t and current_minute >= 15):
            base_time = f"{t:02d}00"
            base_date = now.strftime("%Y%m%d")
            break
            
    return base_date, base_time

def get_weather_status(sky, pty):
    """
    기상청 SKY(하늘상태), PTY(강수형태) 코드를 텍스트와 아이콘으로 변환
    SKY: 1(맑음), 3(구름많음), 4(흐림)
    PTY: 0(없음), 1(비), 2(비/눈), 3(눈), 4(소나기)
    """
    if pty == "0":
        if sky == "1": return "맑음", "☀️"
        if sky == "3": return "구름많음", "⛅"
        if sky == "4": return "흐림", "☁️"
    
    if pty == "1": return "비", "🌧️"
    if pty == "2": return "비/눈", "🌨️"
    if pty == "3": return "눈", "❄️"
    if pty == "4": return "소나기", "🌦️"
    
    return "알 수 없음", "❓"

@app.get("/")
async def read_root(request: Request):
    """
    메인 대시보드 페이지 렌더링
    """
    return templates.TemplateResponse(
        name="index.html", 
        context={"weather": MOCK_WEATHER, "news": MOCK_NEWS},
        request=request
    )

@app.get("/api/weather")
async def get_weather(region: str = "청주"):
    """
    기상청 단기예보 API 연동
    지역별 격자 좌표:
    청주: nx=69, ny=107
    서울: nx=60, ny=127
    광주: nx=58, ny=74
    제주: nx=52, ny=38
    """
    region_map = {
        "청주": {"nx": 69, "ny": 107},
        "서울": {"nx": 60, "ny": 127},
        "광주": {"nx": 58, "ny": 74},
        "제주": {"nx": 52, "ny": 38}
    }
    
    # 기본값은 청주
    coord = region_map.get(region, region_map["청주"])
    nx, ny = coord["nx"], coord["ny"]

    service_key = os.getenv("KMA_SERVICE_KEY")
    if not service_key:
        # Mock 데이터에서도 지역명 반영
        mock_data = MOCK_WEATHER.copy()
        mock_data["city"] = region
        return mock_data

    base_date, base_time = get_kma_base_time()
    url = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
    
    params = {
        "serviceKey": service_key,
        "numOfRows": 1000,
        "pageNo": 1,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }

    try:
        # 기상청 API는 인증키가 인코딩된 상태인 경우가 많아 verify=False 고려
        response = requests.get(url, params=params, verify=False, timeout=10)
        if response.status_code == 200:
            res_json = response.json()
            header = res_json.get("response", {}).get("header", {})
            if header.get("resultCode") != "00":
                print(f"KMA API Error: {header.get('resultMsg')}")
                return MOCK_WEATHER

            items = res_json.get("response", {}).get("body", {}).get("items", {}).get("item", [])
            
            # 데이터 가공 (현재 날씨 및 예보)
            result = {"city": region, "forecast": []}
            daily_data = {} # {date: {TMN: val, TMX: val, SKY: val, PTY: val}}

            now_str = datetime.now().strftime("%Y%m%d")
            
            for item in items:
                fcst_date = item.get("fcstDate")
                category = item.get("category")
                fcst_value = item.get("fcstValue")
                
                if fcst_date not in daily_data:
                    daily_data[fcst_date] = {"TMN": None, "TMX": None, "SKY": "1", "PTY": "0"}
                
                if category == "TMP" and fcst_date == now_str: # 현재 기온 대용
                    result["temp"] = float(fcst_value)
                if category == "SKY":
                    daily_data[fcst_date]["SKY"] = fcst_value
                if category == "PTY":
                    daily_data[fcst_date]["PTY"] = fcst_value
                if category == "TMN":
                    daily_data[fcst_date]["TMN"] = float(fcst_value)
                if category == "TMX":
                    daily_data[fcst_date]["TMX"] = float(fcst_value)

            # 주간 예보 리스트 생성
            for date_str, data in sorted(daily_data.items()):
                date_dt = datetime.strptime(date_str, "%Y%m%d")
                day_name = ["월", "화", "수", "목", "금", "토", "일"][date_dt.weekday()]
                
                # 오늘인 경우 '오늘'로 표시
                display_day = f"{date_dt.month}/{date_dt.day}({day_name})"
                if date_str == now_str:
                    display_day = "오늘"
                
                desc, icon = get_weather_status(data["SKY"], data["PTY"])
                
                result["forecast"].append({
                    "date": date_str,
                    "day": display_day,
                    "min": int(data["TMN"]) if data["TMN"] is not None else None,
                    "max": int(data["TMX"]) if data["TMX"] is not None else None,
                    "sky": data["SKY"],
                    "pty": data["PTY"],
                    "desc": desc,
                    "icon": icon
                })
            
            # 현재 요약 설정
            today_data = daily_data.get(now_str, {"SKY": "1", "PTY": "0"})
            desc, icon = get_weather_status(today_data["SKY"], today_data["PTY"])
            result["description"] = desc
            result["icon"] = icon
            result["sky"] = today_data["SKY"]
            result["pty"] = today_data["PTY"]
            
            return result
        else:
            print(f"KMA API Status Error: {response.status_code}")
            return MOCK_WEATHER
    except Exception as e:
        print(f"KMA API Call Failed: {e}")
        return MOCK_WEATHER

@app.get("/api/quote")
async def get_quote():
    """
    오늘의 명언 무작위 반환
    """
    import random
    return random.choice(QUOTES)

@app.get("/api/news")
async def get_news(category: str = "최신뉴스"):
    """
    네이버 뉴스 검색 - 카테고리별 동적 페칭
    """
    client_id = os.getenv("NAVER_CLIENT_ID")
    client_secret = os.getenv("NAVER_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        return MOCK_NEWS

    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {
        "X-Naver-Client-Id": client_id,
        "X-Naver-Client-Secret": client_secret
    }
    params = {
        "query": category,
        "display": 10,
        "sort": "date"
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            items = response.json().get("items", [])
            news_list = []
            for item in items:
                title = re.sub(r'<[^>]*>', '', item.get("title", ""))
                title = title.replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")
                
                news_list.append({
                    "title": title,
                    "url": item.get("link"),
                    "source": "Naver News"
                })
            return news_list
        else:
            return MOCK_NEWS
    except Exception as e:
        return MOCK_NEWS

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
