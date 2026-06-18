import streamlit as st
import pandas as pd
import yaml
from pathlib import Path

from models.schemas import Task, Developer
from core.ahp_scorer import calculate_priorities
from core.lp_solver import distribute_tasks

st.set_page_config(page_title="TaskPrioritizer", layout="wide")


# Загрузка конфигурации
@st.cache_data
def load_config():
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

config = load_config()
ahp_weights = config['ahp']['weights']

st.title(" TaskPrioritizer: Балансировка нагрузки")

# Инициализация тестовых данных в session_state, если их там еще нет
if 'tasks' not in st.session_state:
    st.session_state.tasks = [
        Task(task_id="T1", name="Настроить БД", urgency=9, complexity=7, value=10, estimated_hours=4.0),
        Task(task_id="T2", name="Написать тесты", urgency=5, complexity=3, value=6, estimated_hours=6.0),
        Task(task_id="T3", name="Обновить UI", urgency=6, complexity=5, value=8, estimated_hours=5.0),
        Task(task_id="T4", name="Исправить баг входа", urgency=10, complexity=4, value=9, estimated_hours=2.0),
        Task(task_id="T5", name="Написать доку", urgency=2, complexity=2, value=4, estimated_hours=8.0),
    ]

if 'devs' not in st.session_state:
    st.session_state.devs = [
        Developer(dev_id="D1", name="Алиса (Senior)", available_hours=8.0),
        Developer(dev_id="D2", name="Никита (Middle)", available_hours=8.0),
    ]

# Разметка UI на две колонки
col1, col2 = st.columns(2)

with col1:
    st.header("Задачи (Бэклог)")
    tasks_df = pd.DataFrame([t.dict() for t in st.session_state.tasks])
    st.dataframe(tasks_df, use_container_width=True)

with col2:
    st.header("💻 Исполнители")
    devs_df = pd.DataFrame([d.dict() for d in st.session_state.devs])
    st.dataframe(devs_df, use_container_width=True)

st.divider()

# Запуск алгоритмов
if st.button("Приоритизировать и Распределить", type="primary"):
    with st.spinner("Считаем матрицы и решаем задачу рюкзака..."):
        
        # 1. Считаем приоритеты (АИИ)
        priorities_list = calculate_priorities(st.session_state.tasks, ahp_weights)
        priorities_dict = dict(priorities_list)
        
        st.subheader("Результаты приоритизации (Метод анализа иерархий)")
        pri_df = pd.DataFrame(priorities_list, columns=["task_id", "Приоритет (Вес)"])
        st.dataframe(pri_df.style.background_gradient(cmap='Greens'), use_container_width=True)
        
        # 2. Балансируем нагрузку (ЛП)
        distribution, status = distribute_tasks(
            st.session_state.tasks, 
            st.session_state.devs, 
            priorities_dict
        )
        
        st.subheader(f"Распределение задач (Статус ЛП: {status})")
        
        if status == "Optimal":
            # Формируем итоговую таблицу для вывода
            results = []
            for t in st.session_state.tasks:
                assigned_dev_id = distribution.get(t.task_id, "Не назначено")
                dev_name = next((d.name for d in st.session_state.devs if d.dev_id == assigned_dev_id), "---")
                results.append({
                    "Задача": t.name,
                    "Исполнитель": dev_name,
                    "Часы": t.estimated_hours,
                    "Ценность": priorities_dict.get(t.task_id, 0)
                })
            
            res_df = pd.DataFrame(results)
            st.table(res_df)
        else:
            st.error("Не удалось найти оптимальное распределение. Проверьте ограничения по часам.")