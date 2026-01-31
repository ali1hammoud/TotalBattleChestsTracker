# 🏆 TB Chest Tracker & Analytics

**[English]** | [Русский](#-tb-chest-tracker--аналитика)

A powerful automation tool for tracking, digitizing, and analyzing chest openings in games. This application combines screen capture automation, optical character recognition (OCR), and an interactive analytics dashboard to give you deep insights into your loot and player performance.

![TB Chest Tracker Interface](TB_Chest_Tracker.jpeg)

## ✨ Key Features

*   **⚡ Automated Capture**: Automatically screenshots chest rewards and navigates through them using simulated clicks.
*   **🔍 AI-Powered OCR**: Uses **PaddleOCR** to accurately extract text from images, identifying Chest Types, Player Names, and Sources.
*   **📊 Interactive Dashboard**: A professional **Streamlit** dashboard to visualize your data.
    *   **Points System**: Custom rules to assign points to different chest types and levels.
    *   **Rankings**: Top Players by Points and Chest Counts.
    *   **Analytics**: Points distribution, trends over time, and detailed data filtering.
*   **⚙️ Points Manager**: Built-in GUI to manage point values for different chests (e.g., Common, Rare, Epic, Ancient) directly within the app.
*   **💾 Database Storage**: All data is securely stored in a local SQLite database (`chests.db`) for persistent tracking.

---

## 🚀 Installation (Step-by-Step for Beginners)

1.  **Install Python**:
    *   Download and install the latest Python from [python.org](https://www.python.org/downloads/).
    *   **Crucial Step**: During installation, make sure to check the box that says **"Add Python to PATH"**.

2.  **Download project**:
    *   Click the green **Code** button on GitHub and choose **Download ZIP**.
    *   Extract (unzip) the folder to your Desktop or preferred location.

3.  **Install Requirements**:
    *   Open the folder where you extracted the files.
    *   **Right-click** in an empty space inside the folder and select **"Open in Terminal"** (or hold Shift + Right-click -> "Open PowerShell window here").
    *   Type the following command and press **Enter**:
        ```bash
        pip install -r requirements.txt
        ```
    *   Wait for the installation to complete.

*Key libraries installed: `paddleocr`, `paddlepaddle`, `pyautogui`, `streamlit`, `plotly`, `pandas`.*

## 🎮 How to Use

### 1. Start the Tracker
Run the main application:
```bash
python TB_Chest_Tracker.py
```

### 2. Configure Capture
*   **Select Folder**: Choose where to save the captured screenshots.
*   **Number of Chests**: Enter the total number of chests to process.
*   **Select Box**: Draw a rectangle around the chest area on your screen.
*   **Select Point**: Choose the screen location where the "Open/Next" button is located.

### 3. Capture & Process
1.  Click **Start Capture**. The tool will screenshot the area and click to advance automatically.
2.  Once finished, click **Start OCR**. This processes all images and saves the data to the database.

### 4. Manage Points
*   Click **Manage Points** in the GUI.
*   Define keywords (e.g., `common`, `epic`, `ancient`) and level ranges (e.g., `10-15`) to assign specific point values.
*   **Persistent Storage**: All your rules are saved to the `chests.db` database. This means you only need to set them up once, and they will be remembered every time you restart the application.
*   *Note: Default rules are pre-loaded but can be fully customized or deleted.*

#### 🧮 How Points Are Calculated
The system intelligently matches your rules to the extracted data:
*   **Rare/Epic Chests**: Identified by looking for "Rare" or "Epic" in the *Source* text.
*   **Bank Chests**: Identified by "Bank" in the *Source* text + the specific material (e.g., "Gold") in the *Chest Type*.
*   **Common Chests**: Identified by "Level [X] Crypt" in the *Source* text.
*   **Level Matching**: After matching the type, the system checks if the chest's level falls within your defined `Min/Max Level` range.

### 5. View Analytics
*   Click **Open Dashboard** to launch the web interface.
*   Explore top players, total points, and chest statistics in your browser.

## 🤝 Contributing
We welcome contributions to the project! Feel free to open issues or submit pull requests to help improve the tool.


---
---

# 🏆 TB Chest Tracker & Аналитика

**[English](#-tb-chest-tracker--analytics)** | [Русский]

Мощный инструмент автоматизации для отслеживания, оцифровки и анализа открытия сундуков в играх. Приложение объединяет автоматический захват экрана, оптическое распознавание текста (OCR) и интерактивную панель аналитики, предоставляя глубокое понимание вашей статистики и игровой эффективности.

## ✨ Основные функции

*   **⚡ Автоматический захват**: Автоматически делает скриншоты наград и переключает их с помощью имитации кликов.
*   **🔍 AI Распознавание (OCR)**: Использует **PaddleOCR** для точного извлечения текста из изображений (Тип сундука, Имя игрока, Источник).
*   **📊 Интерактивный Дашборд**: Профессиональная панель управления на **Streamlit** для визуализации данных.
    *   **Система очков**: Настраиваемые правила для присвоения очков разным типам и уровням сундуков.
    *   **Рейтинги**: Топ игроков по очкам и количеству сундуков.
    *   **Аналитика**: Распределение очков, тренды по времени и детальная фильтрация данных.
*   **⚙️ Менеджер Очков**: Встроенный интерфейс для управления стоимостью очков для разных сундуков (Common, Rare, Epic, Ancient) прямо в приложении.
*   **💾 База данных**: Все данные надежно сохраняются в локальной базе данных SQLite (`chests.db`).

---

## 🚀 Установка (Пошаговая инструкция для новичков)

1.  **Установите Python**:
    *   Скачайте последнюю версию Python с сайта [python.org](https://www.python.org/downloads/).
    *   **Важно**: Во время установки обязательно поставьте галочку **"Add Python to PATH"**.

2.  **Скачайте проект**:
    *   Нажмите зеленую кнопку **Code** на странице GitHub и выберите **Download ZIP**.
    *   Распакуйте архив в папку на вашем компьютере.

3.  **Установите библиотеки**:
    *   Откройте папку с распакованными файлами.
    *   Нажмите **Правую кнопку мыши** на пустом месте в папке и выберите **"Открыть в терминале"** (или зажмите Shift + Правая кнопка -> "Открыть окно PowerShell здесь").
    *   Введите следующую команду и нажмите **Enter**:
        ```bash
        pip install -r requirements.txt
        ```
    *   Дождитесь завершения установки.

*Основные библиотеки: `paddleocr`, `paddlepaddle`, `pyautogui`, `streamlit`, `plotly`, `pandas`.*

## 🎮 Как использовать

### 1. Запуск трекера
Запустите основное приложение:
```bash
python TB_Chest_Tracker.py
```

### 2. Настройка захвата
*   **Select Folder**: Выберите папку для сохранения скриншотов.
*   **Number of Chests**: Введите общее количество сундуков для обработки.
*   **Select Box**: Выделите прямоугольную область с сундуками на экране.
*   **Select Point**: Укажите место на экране, где находится кнопка "Открыть/Далее" (Open/Next).

### 3. Захват и Обработка
1.  Нажмите **Start Capture**. Инструмент начнет делать скриншоты и автоматически кликать для перехода.
2.  После завершения нажмите **Start OCR**. Это запустит распознавание текста и сохранение данных в базу.

### 4. Управление Очками (Points)
*   Нажмите кнопку **Manage Points** в приложении.
*   Определите ключевые слова (например, `common`, `epic`, `ancient`) и диапазоны уровней (например, `10-15`) для назначения очков.
*   **Сохранение настроек**: Все правила сохраняются в базе данных `chests.db`. Вам нужно настроить их только один раз, и они будут доступны при каждом запуске.
*   *Примечание: Правила по умолчанию уже загружены, но их можно полностью изменить.*

#### 🧮 Как начисляются очки
Система использует интеллектуальный алгоритм для сопоставления правил:
*   **Rare/Epic (Редкие/Эпические)**: Определяются по наличию слов "Rare" или "Epic" в поле *Source* (Источник).
*   **Bank (Банковские)**: Определяются по слову "Bank" в поле *Source* и материалу (например, "Gold") в *Chest Type*.
*   **Common (Обычные)**: Определяются по фразе "Level [X] Crypt" в *Source*.
*   **Уровень**: После определения типа система проверяет, попадает ли уровень сундука в заданный вами диапазон `Min/Max Level`.

### 5. Просмотр Аналитики
*   Нажмите **Open Dashboard**, чтобы открыть веб-интерфейс.
*   Изучайте топ игроков, общие очки и статистику по сундукам прямо в браузере.

---

## 🤝 Вклад в проект (Contributing)
Мы приветствуем вклад в развитие проекта! Не стесняйтесь открывать issues или отправлять pull requests для улучшения инструмента.

