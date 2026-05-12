"""
Скрипт для запуска всех сервисов (основной + моки)
Запускает три процесса: мок бара, мок услуг и основной FastAPI сервис
"""

import subprocess
import sys
import time
import signal
import os
from pathlib import Path
from typing import List, Dict


class ServiceManager:
    """Менеджер для запуска и остановки сервисов"""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.processes: Dict[str, subprocess.Popen] = {}
        self.services = [
            {
                "name": "Bar Mock Service",
                "command": [sys.executable, "-m", "uvicorn", "mocks.mock_bar.mock_bar:app", "--port", "8001"],
                "port": 8001,
            },
            {
                "name": "Service Mock Service",
                "command": [sys.executable, "-m", "uvicorn", "mocks.mock_room_service.service_mock:app", "--port", "8002"],
                "port": 8002,
            },
            {
                "name": "Hotel Backend",
                "command": [sys.executable, "-m", "uvicorn", "src.app:app", "--port", "8000"],
                "port": 8000,
            }
        ]

    def start_service(self, service: Dict) -> bool:
        """Запуск одного сервиса"""
        try:
            print(f"🚀 Starting {service['name']} on port {service['port']}...")

            process = subprocess.Popen(
                service["command"],
                cwd=str(self.project_root),
                stdout=None,  # Выводим в консоль
                stderr=None,  # Выводим в консоль
                text=True,
                bufsize=1,
                universal_newlines=True
            )

            self.processes[service["name"]] = process
            return True

        except Exception as e:
            print(f"❌ Failed to start {service['name']}: {e}")
            return False

    def wait_for_port(self, port: int, timeout: int = 10) -> bool:
        """Ожидание, пока порт станет доступным"""
        import socket
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex(('127.0.0.1', port))
                sock.close()
                if result == 0:
                    print(f"   ✅ Port {port} is ready")
                    return True
            except Exception:
                pass
            time.sleep(0.5)
        print(f"   ⚠️ Port {port} not ready after {timeout}s")
        return False

    def run(self):
        """Запуск всех сервисов"""
        print("\n" + "="*50)
        print("🏨 HOTEL BACKEND - Service Manager")
        print(f"📁 Project root: {self.project_root}")
        print("="*50 + "\n")

        # Запускаем все сервисы
        for service in self.services:
            if not self.start_service(service):
                self.stop_all()
                sys.exit(1)
            time.sleep(1.5)  # Пауза между запусками

        # Ожидаем готовности портов
        print("\n⏳ Waiting for services to be ready...")
        for service in self.services:
            self.wait_for_port(service["port"])

        print("\n" + "="*50)
        print("✅ ALL SERVICES ARE RUNNING")
        print("="*50)
        print(f"\n📍 Main API:     http://localhost:8000")
        print(f"📍 Bar Mock:     http://localhost:8001")
        print(f"📍 Service Mock: http://localhost:8002")
        print(f"\n📋 Available endpoints:")
        print(f"   GET  /menu/bar                 - Get bar menu")
        print(f"   POST /orders/                  - Create order")
        print(f"   GET  /orders/{{id}}/status     - Check order status")
        print(f"   DELETE /orders/{{id}}          - Cancel order")
        print(f"   GET  /health                   - Health check")
        print("\n" + "="*50)
        print("Press Ctrl+C to stop all services\n")

        # Обработка сигналов для graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

        # Ожидаем завершения процессов
        try:
            for process in self.processes.values():
                process.wait()
        except KeyboardInterrupt:
            self.stop_all()

    def signal_handler(self, signum, frame):
        """Обработчик сигналов для корректного завершения"""
        print("\n\n🛑 Shutting down services...")
        self.stop_all()
        sys.exit(0)

    def stop_all(self):
        """Остановка всех сервисов"""
        for name, process in self.processes.items():
            if process.poll() is None:  # Если процесс еще работает
                print(f"   Stopping {name}...")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        print("\n✅ All services stopped\n")


def find_project_root() -> Path:
    """Находит корень проекта (там где есть src и mocks)"""
    current = Path.cwd()

    # Проверяем текущую директорию
    if (current / "src" / "app.py").exists() and (current / "mocks").exists():
        return current

    # Проверяем родительские директории (до 3 уровней)
    for parent in [current, current.parent, current.parent.parent]:
        if (parent / "src" / "app.py").exists() and (parent / "mocks").exists():
            return parent

    raise FileNotFoundError(
        "Could not find project root. "
        "Make sure you have 'src/app.py' and 'mocks/' folder in your project structure.\n"
        f"Current directory: {current}"
    )


def main():
    """Основная функция"""
    try:
        project_root = find_project_root()
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        print("\nProject structure should be:")
        print("   project_root/")
        print("   ├── src/")
        print("   │   └── app.py")
        print("   ├── mocks/")
        print("   │   ├── bar_mock.py")
        print("   │   └── service_mock.py")
        print("   └── start.py")
        sys.exit(1)

    # Запускаем менеджер
    manager = ServiceManager(project_root)
    manager.run()


if __name__ == "__main__":
    main()