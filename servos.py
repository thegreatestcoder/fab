
from gpiozero import AngularServo, Servo
from time import monotonic, sleep
from glob import glob
from pathlib import Path

# ==========================================
# НАСТРОЙКИ ПРОГРАММЫ
# ==========================================

DURATION = 30.0       # Продолжительность одного цикла
PAUSE = 10.0          # Пауза между циклами
CYCLES = 5            # Количество циклов

K = 10.0              # Коэффициент скорости
C = 1.0               # Добавка ко времени

MG_PIN = 17           # GPIO17, контакт 11
FS_PIN = 18           # GPIO18, контакт 12

MG_ANGLE = 60         # Угол поворота MG996R

MAX_SPEED = 0.5       # Ограничение команды FS90R
RPM_SCALE = 100.0    # Условный масштаб скорости

# ==========================================
# ЧТЕНИЕ ТЕМПЕРАТУРЫ DS18B20
# ==========================================

def read_temperature():

    sensors = glob("/sys/bus/w1/devices/28-*/w1_slave")

    if not sensors:
        print("Датчик DS18B20 не найден!")
        return None

    sensor_file = Path(sensors[0])

    try:
        data = sensor_file.read_text().splitlines()

        if len(data) < 2:
            print("Ошибка чтения датчика!")
            return None

        if not data[0].strip().endswith("YES"):
            print("Ошибка контрольной суммы датчика!")
            return None

        marker = data[1].find("t=")

        if marker == -1:
            print("Температура не найдена!")
            return None

        temperature = int(
            data[1][marker + 2:]
        ) / 1000.0

        return temperature

    except (OSError, ValueError) as error:
        print(f"Ошибка датчика: {error}")
        return None


# ==========================================
# УПРАВЛЕНИЕ FS90R
# ==========================================

def fs_speed_command(rpm):

    command = rpm / RPM_SCALE

    command = max(0.0, min(command, MAX_SPEED))

    return command


# ==========================================
# ОДИН ЦИКЛ РАБОТЫ
# ==========================================

def run_cycle(cycle_number, mg, fs):

    print(f"\nЦикл {cycle_number} из {CYCLES}")

    start = monotonic()

    try:

        # Поворот MG996R
        mg.angle = MG_ANGLE

        # Работа FS90R в течение 30 секунд
        while monotonic() - start < DURATION:

            t = monotonic() - start

            # Формула изменения скорости
            rpm = K / (t + C)

            # Управляющий сигнал FS90R
            command = fs_speed_command(rpm)

            fs.value = command

            sleep(0.02)

    finally:

        # Остановка FS90R
        fs.value = 0

        # Возвращение MG996R
        mg.angle = 0

        # Время на возвращение
        sleep(1)

    print(f"Цикл {cycle_number} завершён")


# ==========================================
# ГЛАВНАЯ ПРОГРАММА
# ==========================================

def main():

    mg = None
    fs = None

    try:

        # ----------------------------------
        # 1. СЧИТЫВАНИЕ ТЕМПЕРАТУРЫ
        # ----------------------------------

        print("Считываем температуру...")

        temperature = read_temperature()

        if temperature is not None:

            print(
                f"Температура: {temperature:.2f} °C"
            )

        else:

            print("Температура недоступна.")

        # ----------------------------------
        # 2. СОЗДАНИЕ СЕРВОПРИВОДОВ
        # ----------------------------------

        mg = AngularServo(
            MG_PIN,
            min_angle=-90,
            max_angle=90
        )

        fs = Servo(FS_PIN)

        print("\nНачинаем работу сервоприводов.")

        # ----------------------------------
        # 3. ВЫПОЛНЕНИЕ ПЯТИ ЦИКЛОВ
        # ----------------------------------

        for cycle in range(1, CYCLES + 1):

            run_cycle(cycle, mg, fs)

            if cycle < CYCLES:

                print(
                    f"\nПауза {PAUSE} секунд"
                )

                sleep(PAUSE)

        print("\nВсе пять циклов завершены!")

    except KeyboardInterrupt:

        print("\nПрограмма остановлена пользователем.")

    finally:

        # ----------------------------------
        # 4. ЗАВЕРШЕНИЕ РАБОТЫ
        # ----------------------------------

        if fs is not None:
            fs.value = 0
            fs.close()

        if mg is not None:
            mg.angle = 0
            mg.close()

        print("Программа завершена.")


# ==========================================
# ЗАПУСК
# ==========================================

if __name__ == "__main__":
    main()
