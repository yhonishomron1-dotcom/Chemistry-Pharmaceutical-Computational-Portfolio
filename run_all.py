"""Run all tests, regenerate every figure/CSV and rebuild the portfolio PDF."""
import subprocess, sys
subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], check=True)
subprocess.run([sys.executable, "Documentation/build_portfolio.py"], check=True)
