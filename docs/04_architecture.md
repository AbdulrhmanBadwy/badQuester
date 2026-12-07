
badQuester/
│
├── main.py
├── data.json
├── requirements.txt
├── README.md
│
├── assets/
│   └── icons/
│
├── src/
│   ├── __init__.py
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── player.py
│   │   ├── quest.py
│   │   └── daily_quest.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── quest_service.py
│   │   ├── xp_service.py
│   │   ├── streak_service.py
│   │   └── statistics_service.py
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   └── json_manager.py
│   │
│   └── ui/
│       ├── __init__.py
│       ├── app.py
│       ├── components/
│       │   ├── __init__.py
│       │   ├── sidebar.py
│       │   └── quest_card.py
│       │
│       └── screens/
│           ├── __init__.py
│           ├── dashboard.py
│           ├── quests.py
│           ├── quest_form.py
│           ├── quest_details.py
│           ├── statistics.py
│           └── settings.py
│
└── docs/
    ├── 01_data_model.md
    ├── 02_business_rules.md
    ├── 03_ui_screens.md
    └── 04_architecture.md
