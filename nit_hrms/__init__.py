__version__ = "0.0.1"
import os
import oracledb

# ✅ FORCE THICK MODE GLOBALLY
oracle_lib = os.getenv("ORACLE_CLIENT_LIB", "/opt/oracle/instantclient_21_9")

try:
    oracledb.init_oracle_client(lib_dir=oracle_lib)
except Exception:
    pass