import pytest
from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from helpers.data import create_user_data  # Предполагается, что эта функция определена в helpers.data
from helpers.api_methods_for_user import ApiMethods  # Предполагается, что класс ApiMethods определён в helpers.api_methods_for_user
from dotenv import load_dotenv
import os

# Загружаем переменные окружения
load_dotenv()

# Фикстура для запуска браузера
@pytest.fixture(params=["chrome", "firefox"])
def driver(request):
    if request.param == 'chrome':
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
    else:
        service = FirefoxService(GeckoDriverManager().install())
        driver = webdriver.Firefox(service=service)

    yield driver  # Возвращаем драйвер для использования в тестах

    driver.quit()  # Закрываем браузер после завершения теста

# Фикстура для создания нового пользователя
@pytest.fixture(scope="function")
def user():
    data = create_user_data()  # Создаём данные для пользователя

    # Регистрируем нового пользователя
    response = ApiMethods.register_new_user(data['name'], data['email'], data['password'])
    assert response.status_code == 200

    # Логинимся и получаем токены
    login_response = ApiMethods.login({
        'email': data['email'],
        'password': data['password']
    })
    assert login_response.status_code == 200
    tokens = login_response.json()

    yield {
        "tokens": tokens,
        "user_data": data
    }  # Возвращаем данные о пользователе для использования в тестах

    ApiMethods.delete_user(tokens['accessToken'])  # Удаляем пользователя после теста

# Фикстура для авторизованного пользователя
@pytest.fixture(scope="function")
def authorized_user(driver, user):
    driver.get("https://stellarburgers.nomoreparties.site")  # Переход на сайт
    access_token = user['tokens']['accessToken']
    refresh_token = user['tokens']['refreshToken']

    # Устанавливаем токены в localStorage
    driver.execute_script(f"window.localStorage.setItem('accessToken', '{access_token}');")
    driver.execute_script(f"window.localStorage.setItem('refreshToken', '{refresh_token}');")

    driver.refresh()  # Обновляем страницу с токенами
    return user  # Возвращаем данные о пользователе для использования в тестах
