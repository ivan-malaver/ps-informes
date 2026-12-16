"""El motor SQLite de Django, con el controlador de SQLCipher y la llave como primera instrucción de cada conexión."""

import datetime
import decimal
from collections.abc import Mapping
from itertools import tee

from django.db.backends.sqlite3 import base
from django.db.backends.sqlite3._functions import register as register_functions
from django.utils.asyncio import async_unsafe
from django.utils.dateparse import parse_date, parse_datetime, parse_time
from sqlcipher3 import dbapi2 as Database

from nucleo.cifrado import pragma_llave

from . import llave_activa

# Las mismas conversiones que Django registra en sqlite3 (base.py), ahora en el controlador de SQLCipher.
Database.register_converter("bool", b"1".__eq__)
Database.register_converter("date", base.decoder(parse_date))
Database.register_converter("time", base.decoder(parse_time))
Database.register_converter("datetime", base.decoder(parse_datetime))
Database.register_converter("timestamp", base.decoder(parse_datetime))
Database.register_adapter(decimal.Decimal, str)
Database.register_adapter(datetime.date, base.adapt_date)
Database.register_adapter(datetime.datetime, base.adapt_datetime)


class CursorCifrado(Database.Cursor):
    """Equivalente a SQLiteCursorWrapper de Django (que hereda del cursor de sqlite3 y no sirve con SQLCipher):
    convierte los parámetros %s / %(nombre)s de Django al estilo ? / :nombre."""

    convert_query = base.SQLiteCursorWrapper.convert_query

    def execute(self, query, params=None):
        if params is None:
            return super().execute(query)
        nombres = list(params) if isinstance(params, Mapping) else None
        return super().execute(self.convert_query(query, param_names=nombres), params)

    def executemany(self, query, param_list):
        vistazo, param_list = tee(iter(param_list))
        primero = next(vistazo, None)
        nombres = list(primero) if primero and isinstance(primero, Mapping) else None
        return super().executemany(self.convert_query(query, param_names=nombres), param_list)


class Funciones(base.DatabaseWrapper.features_class):
    # La conexión de sqlcipher3 no tiene getlimit(): 999 es el mínimo de cualquier SQLite, así los lotes siempre caben.
    max_query_params = 999


class Operaciones(base.DatabaseWrapper.ops_class):
    def last_executed_query(self, cursor, sql, params):
        # Solo para mostrar consultas en depuración. El original usa getlimit() (no existe en sqlcipher3) para incrustar
        # los parámetros; así además los registros de depuración nunca muestran datos.
        return sql


class DatabaseWrapper(base.DatabaseWrapper):
    Database = Database
    features_class = Funciones
    ops_class = Operaciones

    def create_cursor(self, name=None):
        return self.connection.cursor(factory=CursorCifrado)

    def get_connection_params(self):
        parametros = super().get_connection_params()
        parametros["detect_types"] = Database.PARSE_DECLTYPES | Database.PARSE_COLNAMES
        return parametros

    @async_unsafe
    def get_new_connection(self, conn_params):
        llave = llave_activa()  # BaseBloqueada si todavía no se escribió la contraseña
        conn = Database.connect(**conn_params)
        conn.execute(pragma_llave(llave))  # SQLCipher exige la llave antes de cualquier otra instrucción
        conn.execute("SELECT count(*) FROM sqlite_master")  # falla aquí, y no más adelante, si la llave no corresponde
        # Desde aquí, lo mismo que hace Django en sqlite3/base.py (get_new_connection).
        register_functions(conn)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA legacy_alter_table = OFF")
        for init_command in self.init_commands:
            if init_command := init_command.strip():
                conn.execute(init_command)
        return conn
