#### **№6. Громкость без сюрпризов · 0,7 балла**

Звукорежиссёр меняет громкость записью `speaker.volume = 35`. Но случайно можно ввести и 350! Допишите свойство `volume` в классе `Speaker`, чтобы колонка принимала только значения от 0 до 100 включительно.

```python
speaker = Speaker(60)
speaker.volume  # -> 60
speaker.volume = 20.6
speaker.volume  # -> 21

second = Speaker(100)
second.volume  # -> 100
speaker.volume  # -> 21
```

Геттер возвращает текущую громкость. Сеттер сначала проверяет исходное значение: если оно вне диапазона 0–100, вызовите `ValueError` и сохраните прежнюю громкость. Допустимое значение округлите до целого через `round(value)` и запишите в `_volume`. Например, `20.6` превратится в `21`, а `100.4` вызовет ошибку.

Та же проверка и округление нужны при создании колонки. Конструктор уже обращается к свойству.

Справка: [property](https://docs.python.org/3.14/library/functions.html#property) · [round](https://docs.python.org/3.14/library/functions.html#round).

## **Как запустить тесты**

Из папки задачи:

```bash
python test.py
```

Из корня `HW_Mini`:

```bash
python -m pytest HW_3/06_volume_level/test.py
```
