"""Готовая подготовка таблиц и основы графиков для Big HW 3.

Здесь находятся готовые таблицы и основы, которые студент дорабатывает в ноутбуке.
Функции создают новые таблицы или фигуры и не изменяют входные данные.
"""

from pathlib import Path

import numpy as np
import pandas as pd


def load_data(data_dir="data"):
    """Читает архив, добавляет дату и названия перевозчиков. Пропуски не заполняет."""
    flights = pd.read_csv(Path(data_dir) / "flights.csv.gz").rename(
        columns={"rownames": "flight_id"}
    )
    airlines = pd.read_csv(Path(data_dir) / "airlines.csv.gz").rename(
        columns={"name": "carrier_name"}
    )
    airports = pd.read_csv(Path(data_dir) / "airports.csv.gz")
    flights["date"] = pd.to_datetime(flights[["year", "month", "day"]])
    flights = flights.merge(
        airlines[["carrier", "carrier_name"]], on="carrier", validate="many_to_one"
    )
    known_departures = flights.dropna(subset=["dep_delay"]).copy()
    paired = flights.dropna(subset=["dep_delay", "arr_delay"]).copy()
    known_departures["late"] = known_departures["dep_delay"] >= 15
    return flights, airports, known_departures, paired


def popular_destinations(flights, airports):
    """Десять направлений с наибольшим числом записей; название или код аэропорта."""
    route_counts = (
        flights.groupby("dest").size().nlargest(10).rename("flights_n").reset_index()
    )
    route_counts = route_counts.merge(
        airports[["faa", "name"]],
        left_on="dest",
        right_on="faa",
        how="left",
        validate="many_to_one",
    )
    route_counts["name"] = route_counts["name"].fillna(route_counts["dest"])
    return route_counts


def box_statistics(known_departures):
    """Квартили, усы и среднее трёх крупнейших по числу известных вылетов перевозчиков."""
    largest = known_departures["carrier_name"].value_counts().head(3).index.tolist()
    box_rows = []
    for name in largest:
        values = known_departures.loc[
            known_departures["carrier_name"] == name, "dep_delay"
        ]
        q1, median, q3 = values.quantile([0.25, 0.5, 0.75])
        iqr = q3 - q1
        within = values[(values >= q1 - 1.5 * iqr) & (values <= q3 + 1.5 * iqr)]
        box_rows.append(
            dict(
                name=name,
                q1=q1,
                median=median,
                q3=q3,
                lower=within.min(),
                upper=within.max(),
                mean=values.mean(),
                n=len(values),
            )
        )
    box_summary = pd.DataFrame(box_rows)
    return box_summary


def daily_statistics(flights):
    """Дневные средние среди известных задержек; пропуски не заменяются нулями."""
    daily = flights.groupby("date", sort=True).agg(
        mean=("dep_delay", "mean"), n=("dep_delay", "count"),
        records=("dep_delay", "size"),
    ).reset_index()
    # Каждому дню в окне соответствует одинаковый вес.
    daily["rolling_7"] = daily["mean"].rolling(7, min_periods=7).mean()
    return daily


def airport_weather_daily(flights, data_dir="data"):
    """Сопоставляет рейсы и видимость по аэропорту и местной календарной дате.

    n – известные задержки, records – все записи рейсов;
    weather_n – число часовых наблюдений с известной видимостью.
    """
    weather = pd.read_csv(Path(data_dir) / "weather.csv.gz")
    weather["date"] = pd.to_datetime(weather[["year", "month", "day"]])
    weather["visibility_km"] = weather["visib"] * 1.609344
    observations = weather.groupby(["date", "origin"]).agg(
        visibility_km=("visibility_km", "median"),
        weather_n=("visibility_km", "count"),
    )
    departures = flights.groupby(["date", "origin"]).agg(
        delay_min=("dep_delay", "mean"), n=("dep_delay", "count"),
        records=("dep_delay", "size"),
    )
    return departures.join(observations, how="left", validate="one_to_one").reset_index()


def hourly_statistics(known_departures):
    """Доля задержек от 15 минут и размер группы для каждого дня недели и часа."""
    heat_data = known_departures.assign(weekday=known_departures["date"].dt.dayofweek)
    heat_summary = heat_data.groupby(["weekday", "hour"]).agg(
        share=("late", "mean"), n=("late", "size")
    )
    shares = heat_summary["share"].unstack().reindex(index=range(7), columns=range(24))
    sizes = heat_summary["n"].unstack().reindex(index=range(7), columns=range(24))
    return shares, sizes


def hierarchy_counts(flights):
    """Число записей по аэропорту, перевозчику и категории задержки, включая пропуски."""
    # Для иерархии сохраняем неизвестные задержки отдельной категорией.
    status = pd.Series("0 < задержка < 15", index=flights.index)
    status = status.mask(flights["dep_delay"] <= 0, "задержка ≤ 0")
    status = status.mask(flights["dep_delay"] >= 15, "задержка ≥ 15")
    status = status.mask(flights["dep_delay"].isna(), "нет данных")
    hierarchy = (
        flights.assign(status=status)
        .groupby(["origin", "carrier_name", "status"])
        .size()
        .rename("n")
        .reset_index()
    )
    all_carriers = (
        flights.groupby("carrier_name").size().sort_values().rename("n").reset_index()
    )
    return hierarchy, all_carriers


def transition_counts(paired):
    """Переходы между категориями задержки; доля считается внутри категории вылета."""
    status_labels = ["задержка ≤ 0", "0 < задержка < 15", "задержка ≥ 15"]

    def classify_delay(values):
        return pd.Series(
            np.select(
                [values <= 0, values >= 15],
                [status_labels[0], status_labels[2]],
                default=status_labels[1],
            ),
            index=values.index,
        )

    transitions = paired.assign(
        departure=classify_delay(paired["dep_delay"]),
        arrival=classify_delay(paired["arr_delay"]),
    )
    flows = (
        transitions.groupby(["departure", "arrival"]).size().rename("n").reset_index()
    )
    # Слева индексы 0–2, справа 3–5: одинаковые категории имеют разные роли.
    flows["source"] = flows["departure"].map(
        {name: i for i, name in enumerate(status_labels)}
    )
    flows["target"] = flows["arrival"].map(
        {name: i + 3 for i, name in enumerate(status_labels)}
    )
    flows["source_n"] = flows.groupby("departure")["n"].transform("sum")
    flows["share"] = flows["n"] / flows["source_n"]
    node_labels = [
        f"{side}: {label}" for side in ["Вылет", "Прилёт"] for label in status_labels
    ]
    return flows, node_labels


def make_weather_panels(event_days, template="plotly_white"):
    """По две линии на аэропорт: задержка и видимость. Аэропорты по алфавиту."""
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        subplot_titles=["Средняя задержка вылета", "Медианная видимость"],
    )
    for airport in sorted(event_days["origin"].unique()):
        data = event_days.loc[event_days["origin"] == airport].sort_values("date")
        for row, field in enumerate(["delay_min", "visibility_km"], start=1):
            hover_columns = ["n", "records"] if row == 1 else ["weather_n"]
            # Одна группа легенды скрывает обе линии аэропорта вместе.
            fig.add_trace(go.Scatter(
                x=data["date"], y=data[field], name=airport, legendgroup=airport,
                mode="lines+markers", line_color="#999999", showlegend=(row == 1),
                customdata=data[hover_columns],
            ), row=row, col=1)
    fig.update_yaxes(title_text="Задержка, мин", rangemode="tozero", row=1, col=1)
    fig.update_yaxes(title_text="Видимость, км", rangemode="tozero", row=2, col=1)
    fig.update_xaxes(title_text="Местная дата", tickformat="%d.%m", row=2, col=1)
    fig.update_layout(template=template, height=650)
    return fig


def comparison_statistics(known_departures):
    """UA и F9: все известные задержки и срез LGA → DEN; вход не изменяется."""
    all_routes = known_departures.loc[
        known_departures["carrier"].isin(["UA", "F9"])
    ].assign(scope="Все направления")
    selected = all_routes.loc[
        (all_routes["origin"] == "LGA") & (all_routes["dest"] == "DEN")
    ].assign(scope="LGA → DEN")
    return pd.concat([all_routes, selected]).groupby(["scope", "carrier"]).agg(
        share=("late", "mean"), late_n=("late", "sum"), n=("late", "size"),
    ).reset_index()
