import os
import sys
import time
import json
import socket
import logging
import platform
import psutil 
import requests
import cpuinfo

nome_comercial_cpu = platform.processor() 

print(nome_comercial_cpu)
info_cpu = cpuinfo.get_cpu_info()
print(f"Modelo detalhado: {info_cpu['brand_raw']}")