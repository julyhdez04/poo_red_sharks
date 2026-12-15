"""Punto de entrada del dashboard.

    python main.py          abre el dashboard
    python main.py --demo   lo abre y arranca con datos simulados (sin hardware)
"""
import argparse

from dashboard_hmi import DashboardHMI


def main():
    parser = argparse.ArgumentParser(description="Dashboard HMI de la estación meteorológica LoRa")
    parser.add_argument("--demo", action="store_true",
                        help="inicia con datos simulados, sin necesidad de la Pico")
    args = parser.parse_args()
    DashboardHMI(demo=args.demo).ejecutar()


if __name__ == "__main__":
    main()
