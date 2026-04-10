// My Personal Dashboard - Frontend Logic
// @개발자_리

document.addEventListener('DOMContentLoaded', () => {
    console.log('Dashboard Initialized');
    
    // 초기 동기화
    startClock();
    updateGreeting();
    refreshData();
    
    // 뉴스 탭 이벤트 리스너 설정
    setupNewsTabs();
    
    // 날씨 지역 이벤트 리스너 설정
    setupWeatherRegions();
    
    // 할 일 목록 이벤트 리스너 설정
    setupTodo();
    
    // 주기에 맞춰 데이터 자동 갱신 (10분마다)
    setInterval(() => {
        refreshData();
    }, 600000);
});

/**
 * 날씨 지역 선택 버튼 이벤트 설정
 */
function setupWeatherRegions() {
    const btns = document.querySelectorAll('.region-btn');
    btns.forEach(btn => {
        btn.addEventListener('click', async () => {
            // 활성 버튼 스타일 변경
            btns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            const region = btn.getAttribute('data-region');
            
            // 데이터 로딩 중 표시
            const infoContainer = document.getElementById('weather-container');
            const forecastContainer = document.getElementById('forecast-container');
            [infoContainer, forecastContainer].forEach(c => {
                if (c) c.style.opacity = '0.5';
            });
            
            try {
                const response = await fetch(`/api/weather?region=${encodeURIComponent(region)}`);
                if (response.ok) {
                    updateWeatherUI(await response.json());
                }
            } catch (error) {
                console.error('Failed to fetch regional weather:', error);
            } finally {
                [infoContainer, forecastContainer].forEach(c => {
                    if (c) c.style.opacity = '1';
                });
            }
        });
    });
}

/**
 * 뉴스 카테고리 탭 클릭 이벤트 설정
 */
function setupNewsTabs() {
    const tabs = document.querySelectorAll('.tab-btn');
    tabs.forEach(tab => {
        tab.addEventListener('click', async () => {
            // 활성 탭 스타일 변경
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            const category = tab.getAttribute('data-category');
            
            // 데이터 로딩 중 표시
            const container = document.getElementById('news-container');
            container.style.opacity = '0.5';
            
            try {
                const response = await fetch(`/api/news?category=${encodeURIComponent(category)}`);
                if (response.ok) {
                    updateNewsUI(await response.json());
                }
            } catch (error) {
                console.error('Failed to fetch news category:', error);
            } finally {
                container.style.opacity = '1';
            }
        });
    });
}

/**
 * 실시간 디지털 시계 로직
 */
function startClock() {
    const clockElement = document.getElementById('clock');
    if (!clockElement) return;

    function update() {
        const now = new Date();
        const hours = String(now.getHours()).padStart(2, '0');
        const minutes = String(now.getMinutes()).padStart(2, '0');
        const seconds = String(now.getSeconds()).padStart(2, '0');
        clockElement.textContent = `${hours}:${minutes}:${seconds}`;
        
        // 정각마다 인사말 업데이트
        if (minutes === '00' && seconds === '00') {
            updateGreeting();
        }
    }
    
    update();
    setInterval(update, 1000);
}

/**
 * 시간에 따른 인사말 업데이트
 */
function updateGreeting() {
    const greetingElement = document.getElementById('greeting');
    if (!greetingElement) return;

    const hour = new Date().getHours();
    let message = "안녕하세요!";

    if (hour >= 5 && hour < 12) message = "좋은 아침입니다! ☀️";
    else if (hour >= 12 && hour < 18) message = "즐거운 오후 되세요! ☕";
    else if (hour >= 18 && hour < 22) message = "편안한 저녁 보내세요! 🌙";
    else message = "오늘 하루도 수고 많으셨어요! ✨";

    greetingElement.textContent = message;
}

/**
 * 서버 API로부터 모든 데이터를 가져와 화면을 갱신합니다.
 */
async function refreshData() {
    try {
        const [weatherRes, newsRes, quoteRes] = await Promise.all([
            fetch('/api/weather'),
            fetch('/api/news'),
            fetch('/api/quote')
        ]);
        
        if (weatherRes.ok) updateWeatherUI(await weatherRes.json());
        if (newsRes.ok) {
            // 현재 활성화된 탭에 맞춰 뉴스 업데이트 (초기 로딩 시 기본값)
            const activeTab = document.querySelector('.tab-btn.active');
            const category = activeTab ? activeTab.getAttribute('data-category') : '최신뉴스';
            // 초기 로딩 시에는 기본 최신뉴스를 가져옴 (newsRes는 기본 category=최신뉴스 호출 결과임)
            updateNewsUI(await newsRes.json());
        }
        if (quoteRes.ok) updateQuoteUI(await quoteRes.json());
            
        console.log('All data refreshed at:', new Date().toLocaleTimeString());
    } catch (error) {
        console.error('Failed to refresh data:', error);
    }
}

/**
 * 날씨 UI 업데이트
 */
function updateWeatherUI(data) {
    // 현재 날씨 업데이트
    const weatherContainer = document.getElementById('weather-container');
    if (weatherContainer) {
        weatherContainer.innerHTML = `
            <div class="weather-city">${data.city}</div>
            <div class="weather-temp">${data.temp ? data.temp.toFixed(1) + '°C' : '--°C'}</div>
            <div class="weather-desc">${data.icon || ''} ${data.description || '데이터 오류'}</div>
        `;
    }

    // 주간 예보 업데이트
    const forecastContainer = document.getElementById('forecast-container');
    if (forecastContainer && data.forecast) {
        forecastContainer.innerHTML = data.forecast.map(item => `
            <div class="forecast-item">
                <div class="fcst-day">${item.day}</div>
                <div class="fcst-icon">${item.icon}</div>
                <div class="fcst-temp">
                    <span class="fcst-high">${item.max !== null ? item.max + '°' : '--'}</span>
                    <span class="fcst-low">${item.min !== null ? item.min + '°' : '--'}</span>
                </div>
            </div>
        `).join('');
    }
}

/**
 * 뉴스 UI 업데이트
 */
function updateNewsUI(data) {
    const container = document.getElementById('news-container');
    if (!container) return;
    
    if (data.length === 0) {
        container.innerHTML = '<div class="news-empty">뉴스를 찾을 수 없습니다.</div>';
        return;
    }

    container.innerHTML = data.map(item => `
        <div class="news-item">
            <a href="${item.url}" target="_blank">${item.title}</a>
            <div class="news-source">${item.source}</div>
        </div>
    `).join('');
    
    // 페이드인 효과 재적용
    container.animate([
        { opacity: 0, transform: 'translateY(10px)' },
        { opacity: 1, transform: 'translateY(0)' }
    ], { duration: 400, easing: 'ease-out' });
}

/**
 * 명언 UI 업데이트
 */
function updateQuoteUI(data) {
    const container = document.getElementById('quote-container');
    if (!container) return;

    container.innerHTML = `
        <p class="quote-text">"${data.text}"</p>
        <p class="quote-author">- ${data.author}</p>
    `;
}

/**
 * 할 일 목록(To-Do) 관련 로직
 */
function setupTodo() {
    const input = document.getElementById('todo-input');
    const addBtn = document.getElementById('todo-add');
    const container = document.getElementById('todo-container');
    
    if (!input || !addBtn || !container) return;

    // LocalStorage에서 불러오기
    let todos = JSON.parse(localStorage.getItem('dashboard-todos') || '[]');
    
    const render = () => {
        container.innerHTML = todos.map((todo, index) => `
            <div class="todo-item ${todo.completed ? 'completed' : ''}">
                <div class="todo-check" onclick="toggleTodo(${index})">${todo.completed ? '✅' : '⭕'}</div>
                <div class="todo-text">${todo.text}</div>
                <div class="todo-delete" onclick="deleteTodo(${index})">🗑️</div>
            </div>
        `).join('');
        localStorage.setItem('dashboard-todos', JSON.stringify(todos));
    };

    window.toggleTodo = (index) => {
        todos[index].completed = !todos[index].completed;
        render();
    };

    window.deleteTodo = (index) => {
        todos = todos.filter((_, i) => i !== index);
        render();
    };

    const add = () => {
        const text = input.value.trim();
        if (text) {
            todos.push({ text, completed: false });
            input.value = '';
            render();
        }
    };

    addBtn.addEventListener('click', add);
    input.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') add();
    });

    render();
}
