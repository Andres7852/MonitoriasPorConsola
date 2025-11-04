"""
Sistema de Gestión de Monitorías - Versión Consola
Aplicación completa con todas las funcionalidades del sistema web
"""

import os
import sqlite3
import hashlib
import datetime
import json
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass, field
from pathlib import Path

# ==================== MODELOS DE DATOS ====================

@dataclass
class User:
    """Modelo de Usuario"""
    id: Optional[int] = None
    nombre: str = ""
    email: str = ""
    password_hash: str = ""
    role: str = ""  # estudiante, profesor, decano
    carrera: Optional[str] = None
    semestre: Optional[int] = None
    access_code: Optional[str] = None
    
    def set_password(self, password: str):
        """Hashea y establece la contraseña"""
        self.password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    def check_password(self, password: str) -> bool:
        """Verifica si la contraseña es correcta"""
        return self.password_hash == hashlib.sha256(password.encode()).hexdigest()


@dataclass
class Materia:
    """Modelo de Materia"""
    id: Optional[int] = None
    nombre: str = ""


@dataclass
class Monitoria:
    """Modelo de Monitoría"""
    id: Optional[int] = None
    materia_id: int = 0
    titulo: str = ""
    profesor_id: int = 0
    monitor_estudiante_id: Optional[int] = None
    horas_requeridas: int = 20
    horas_completadas: int = 0
    activa: bool = False
    doc_filename: Optional[str] = None
    
    # Relaciones (se llenan cuando sea necesario)
    materia: Optional[Materia] = None
    profesor: Optional[User] = None
    monitor: Optional[User] = None


@dataclass
class Postulacion:
    """Modelo de Postulación"""
    id: Optional[int] = None
    estudiante_id: int = 0
    monitoria_id: int = 0
    cv_filename: Optional[str] = None
    cedula_filename: Optional[str] = None
    photo_filename: Optional[str] = None
    estado: str = 'pendiente'  # pendiente, aceptado, rechazado
    
    # Relaciones
    estudiante: Optional[User] = None
    monitoria: Optional[Monitoria] = None


@dataclass
class Asistencia:
    """Modelo de Asistencia"""
    id: Optional[int] = None
    monitoria_id: int = 0
    fecha: datetime.date = field(default_factory=datetime.date.today)
    fecha_subida: datetime.datetime = field(default_factory=datetime.datetime.now)
    archivo: Optional[str] = None
    notas: Optional[str] = None
    
    # Relaciones
    monitoria: Optional[Monitoria] = None


# ==================== BASE DE DATOS ====================

class Database:
    """Gestor de base de datos"""
    
    def __init__(self, db_path: str = "monitorias_consola.db"):
        self.db_path = db_path
        self.conn = None
        self.init_database()
    
    def get_connection(self) -> sqlite3.Connection:
        """Obtiene conexión a la base de datos"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
        return self.conn
    
    def init_database(self):
        """Inicializa la base de datos y crea las tablas"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tabla users
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                carrera TEXT,
                semestre INTEGER,
                access_code TEXT
            )
        ''')
        
        # Tabla materias
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS materias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT UNIQUE NOT NULL
            )
        ''')
        
        # Tabla monitorias
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monitorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                materia_id INTEGER NOT NULL,
                titulo TEXT,
                profesor_id INTEGER NOT NULL,
                monitor_estudiante_id INTEGER,
                horas_requeridas INTEGER DEFAULT 20,
                horas_completadas INTEGER DEFAULT 0,
                activa BOOLEAN DEFAULT 0,
                doc_filename TEXT,
                FOREIGN KEY (materia_id) REFERENCES materias(id),
                FOREIGN KEY (profesor_id) REFERENCES users(id),
                FOREIGN KEY (monitor_estudiante_id) REFERENCES users(id)
            )
        ''')
        
        # Tabla postulaciones
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS postulaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                estudiante_id INTEGER NOT NULL,
                monitoria_id INTEGER NOT NULL,
                cv_filename TEXT,
                cedula_filename TEXT,
                photo_filename TEXT,
                estado TEXT DEFAULT 'pendiente',
                FOREIGN KEY (estudiante_id) REFERENCES users(id),
                FOREIGN KEY (monitoria_id) REFERENCES monitorias(id)
            )
        ''')
        
        # Tabla asistencias
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS asistencias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                monitoria_id INTEGER NOT NULL,
                fecha DATE NOT NULL,
                fecha_subida DATETIME NOT NULL,
                archivo TEXT,
                notas TEXT,
                FOREIGN KEY (monitoria_id) REFERENCES monitorias(id)
            )
        ''')
        
        conn.commit()
        self.seed_materias()
    
    def seed_materias(self):
        """Puebla las materias iniciales"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM materias")
        if cursor.fetchone()[0] == 0:
            materias = [
                'Matemáticas I', 'Física I', 'Programación I', 
                'Estructuras de Datos', 'Bases de Datos',
                'Ingeniería de Sistemas', 'Ingeniería Industrial', 
                'Ingeniería Civil', 'Ingeniería Electrónica'
            ]
            for m in materias:
                cursor.execute("INSERT INTO materias (nombre) VALUES (?)", (m,))
            conn.commit()
    
    def close(self):
        """Cierra la conexión"""
        if self.conn:
            self.conn.close()
            self.conn = None


# ==================== REPOSITORIOS (CRUD) ====================

class UserRepository:
    """Repositorio para gestionar usuarios"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create(self, user: User) -> User:
        """Crea un nuevo usuario"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO users (nombre, email, password_hash, role, carrera, semestre, access_code)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user.nombre, user.email, user.password_hash, user.role, 
              user.carrera, user.semestre, user.access_code))
        
        user.id = cursor.lastrowid
        conn.commit()
        return user
    
    def get_by_id(self, user_id: int) -> Optional[User]:
        """Obtiene usuario por ID"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        
        if row:
            return User(**dict(row))
        return None
    
    def get_by_email(self, email: str) -> Optional[User]:
        """Obtiene usuario por email"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        
        if row:
            return User(**dict(row))
        return None
    
    def get_all(self) -> List[User]:
        """Obtiene todos los usuarios"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users")
        return [User(**dict(row)) for row in cursor.fetchall()]


class MateriaRepository:
    """Repositorio para gestionar materias"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def get_all(self) -> List[Materia]:
        """Obtiene todas las materias"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM materias ORDER BY nombre")
        return [Materia(**dict(row)) for row in cursor.fetchall()]
    
    def get_by_id(self, materia_id: int) -> Optional[Materia]:
        """Obtiene materia por ID"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM materias WHERE id = ?", (materia_id,))
        row = cursor.fetchone()
        
        if row:
            return Materia(**dict(row))
        return None


class MonitoriaRepository:
    """Repositorio para gestionar monitorías"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create(self, monitoria: Monitoria) -> Monitoria:
        """Crea una nueva monitoría"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO monitorias (materia_id, titulo, profesor_id, monitor_estudiante_id,
                                   horas_requeridas, horas_completadas, activa, doc_filename)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (monitoria.materia_id, monitoria.titulo, monitoria.profesor_id,
              monitoria.monitor_estudiante_id, monitoria.horas_requeridas,
              monitoria.horas_completadas, monitoria.activa, monitoria.doc_filename))
        
        monitoria.id = cursor.lastrowid
        conn.commit()
        return monitoria
    
    def get_by_id(self, monitoria_id: int) -> Optional[Monitoria]:
        """Obtiene monitoría por ID"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM monitorias WHERE id = ?", (monitoria_id,))
        row = cursor.fetchone()
        
        if row:
            return Monitoria(**dict(row))
        return None
    
    def get_all_activas(self) -> List[Monitoria]:
        """Obtiene todas las monitorías activas"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM monitorias WHERE activa = 1")
        return [Monitoria(**dict(row)) for row in cursor.fetchall()]
    
    def get_pendientes(self) -> List[Monitoria]:
        """Obtiene monitorías pendientes de aprobación"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM monitorias WHERE activa = 0")
        return [Monitoria(**dict(row)) for row in cursor.fetchall()]
    
    def get_by_profesor(self, profesor_id: int, activa: Optional[bool] = None) -> List[Monitoria]:
        """Obtiene monitorías de un profesor"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        if activa is None:
            cursor.execute("SELECT * FROM monitorias WHERE profesor_id = ?", (profesor_id,))
        else:
            cursor.execute("SELECT * FROM monitorias WHERE profesor_id = ? AND activa = ?", 
                          (profesor_id, activa))
        
        return [Monitoria(**dict(row)) for row in cursor.fetchall()]
    
    def get_by_monitor(self, monitor_id: int) -> List[Monitoria]:
        """Obtiene monitorías donde el estudiante es monitor"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM monitorias WHERE monitor_estudiante_id = ?", (monitor_id,))
        return [Monitoria(**dict(row)) for row in cursor.fetchall()]
    
    def update(self, monitoria: Monitoria):
        """Actualiza una monitoría"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE monitorias 
            SET materia_id = ?, titulo = ?, profesor_id = ?, monitor_estudiante_id = ?,
                horas_requeridas = ?, horas_completadas = ?, activa = ?, doc_filename = ?
            WHERE id = ?
        ''', (monitoria.materia_id, monitoria.titulo, monitoria.profesor_id,
              monitoria.monitor_estudiante_id, monitoria.horas_requeridas,
              monitoria.horas_completadas, monitoria.activa, monitoria.doc_filename,
              monitoria.id))
        
        conn.commit()
    
    def delete(self, monitoria_id: int):
        """Elimina una monitoría"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM monitorias WHERE id = ?", (monitoria_id,))
        conn.commit()


class PostulacionRepository:
    """Repositorio para gestionar postulaciones"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create(self, postulacion: Postulacion) -> Postulacion:
        """Crea una nueva postulación"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO postulaciones (estudiante_id, monitoria_id, cv_filename,
                                      cedula_filename, photo_filename, estado)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (postulacion.estudiante_id, postulacion.monitoria_id, postulacion.cv_filename,
              postulacion.cedula_filename, postulacion.photo_filename, postulacion.estado))
        
        postulacion.id = cursor.lastrowid
        conn.commit()
        return postulacion
    
    def get_by_id(self, postulacion_id: int) -> Optional[Postulacion]:
        """Obtiene postulación por ID"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM postulaciones WHERE id = ?", (postulacion_id,))
        row = cursor.fetchone()
        
        if row:
            return Postulacion(**dict(row))
        return None
    
    def get_by_estudiante(self, estudiante_id: int) -> List[Postulacion]:
        """Obtiene postulaciones de un estudiante"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM postulaciones WHERE estudiante_id = ?", (estudiante_id,))
        return [Postulacion(**dict(row)) for row in cursor.fetchall()]
    
    def get_by_monitoria(self, monitoria_id: int, estado: Optional[str] = None) -> List[Postulacion]:
        """Obtiene postulaciones de una monitoría"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        if estado:
            cursor.execute(
                "SELECT * FROM postulaciones WHERE monitoria_id = ? AND estado = ?",
                (monitoria_id, estado)
            )
        else:
            cursor.execute("SELECT * FROM postulaciones WHERE monitoria_id = ?", (monitoria_id,))
        
        return [Postulacion(**dict(row)) for row in cursor.fetchall()]
    
    def existe_postulacion(self, estudiante_id: int, monitoria_id: int) -> bool:
        """Verifica si existe una postulación"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT COUNT(*) FROM postulaciones WHERE estudiante_id = ? AND monitoria_id = ?",
            (estudiante_id, monitoria_id)
        )
        return cursor.fetchone()[0] > 0
    
    def update(self, postulacion: Postulacion):
        """Actualiza una postulación"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE postulaciones 
            SET estudiante_id = ?, monitoria_id = ?, cv_filename = ?, 
                cedula_filename = ?, photo_filename = ?, estado = ?
            WHERE id = ?
        ''', (postulacion.estudiante_id, postulacion.monitoria_id, postulacion.cv_filename,
              postulacion.cedula_filename, postulacion.photo_filename, postulacion.estado,
              postulacion.id))
        
        conn.commit()


class AsistenciaRepository:
    """Repositorio para gestionar asistencias"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create(self, asistencia: Asistencia) -> Asistencia:
        """Crea una nueva asistencia"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO asistencias (monitoria_id, fecha, fecha_subida, archivo, notas)
            VALUES (?, ?, ?, ?, ?)
        ''', (asistencia.monitoria_id, asistencia.fecha, asistencia.fecha_subida,
              asistencia.archivo, asistencia.notas))
        
        asistencia.id = cursor.lastrowid
        conn.commit()
        return asistencia
    
    def get_by_monitoria(self, monitoria_id: int) -> List[Asistencia]:
        """Obtiene asistencias de una monitoría"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM asistencias WHERE monitoria_id = ? ORDER BY fecha_subida DESC",
            (monitoria_id,)
        )
        
        result = []
        for row in cursor.fetchall():
            row_dict = dict(row)
            # Convertir strings a objetos datetime
            if row_dict['fecha']:
                row_dict['fecha'] = datetime.datetime.strptime(row_dict['fecha'], '%Y-%m-%d').date()
            if row_dict['fecha_subida']:
                row_dict['fecha_subida'] = datetime.datetime.strptime(
                    row_dict['fecha_subida'], '%Y-%m-%d %H:%M:%S.%f'
                )
            result.append(Asistencia(**row_dict))
        
        return result


# ==================== SERVICIOS DE NEGOCIO ====================

class AuthService:
    """Servicio de autenticación"""
    
    VALID_PROF_CODES = {'PROF2024A', 'PROF2024B'}
    VALID_DEC_CODES = {'DEC2024X'}
    
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo
    
    def register(self, nombre: str, email: str, password: str, role: str,
                 carrera: Optional[str] = None, semestre: Optional[int] = None,
                 access_code: Optional[str] = None) -> Tuple[bool, str, Optional[User]]:
        """
        Registra un nuevo usuario
        Retorna: (éxito, mensaje, usuario)
        """
        # Validar email único
        if self.user_repo.get_by_email(email):
            return False, "El correo ya está registrado", None
        
        # Validar códigos para profesor/decano
        if role == 'profesor' and access_code not in self.VALID_PROF_CODES:
            return False, "Código de profesor inválido", None
        
        if role == 'decano' and access_code not in self.VALID_DEC_CODES:
            return False, "Código de decano inválido", None
        
        # Crear usuario
        user = User(
            nombre=nombre,
            email=email,
            role=role,
            carrera=carrera,
            semestre=semestre,
            access_code=access_code
        )
        user.set_password(password)
        
        user = self.user_repo.create(user)
        return True, "Usuario creado exitosamente", user
    
    def login(self, email: str, password: str) -> Tuple[bool, str, Optional[User]]:
        """
        Inicia sesión
        Retorna: (éxito, mensaje, usuario)
        """
        user = self.user_repo.get_by_email(email)
        
        if not user:
            return False, "Usuario no encontrado", None
        
        if not user.check_password(password):
            return False, "Contraseña incorrecta", None
        
        return True, f"Bienvenido {user.nombre}", user


class MonitoriaService:
    """Servicio para gestión de monitorías"""
    
    def __init__(self, monitoria_repo: MonitoriaRepository, materia_repo: MateriaRepository,
                 user_repo: UserRepository):
        self.monitoria_repo = monitoria_repo
        self.materia_repo = materia_repo
        self.user_repo = user_repo
    
    def crear_solicitud(self, profesor_id: int, materia_id: int, horas: int,
                       doc_filename: Optional[str] = None) -> Tuple[bool, str, Optional[Monitoria]]:
        """Crea una solicitud de monitoría"""
        # Verificar si ya existe monitoría activa para esa materia
        todas = self.monitoria_repo.get_all_activas()
        for m in todas:
            if m.materia_id == materia_id:
                return False, "Ya existe una monitoría activa para esta materia", None
        
        materia = self.materia_repo.get_by_id(materia_id)
        if not materia:
            return False, "Materia no encontrada", None
        
        monitoria = Monitoria(
            materia_id=materia_id,
            titulo=f"Solicitud de monitoría {materia.nombre}",
            profesor_id=profesor_id,
            horas_requeridas=horas,
            activa=False,
            doc_filename=doc_filename
        )
        
        monitoria = self.monitoria_repo.create(monitoria)
        return True, "Solicitud creada. Espera aprobación del decano", monitoria
    
    def aprobar_monitoria(self, monitoria_id: int) -> Tuple[bool, str]:
        """Aprueba una monitoría (solo decano)"""
        monitoria = self.monitoria_repo.get_by_id(monitoria_id)
        
        if not monitoria:
            return False, "Monitoría no encontrada"
        
        if monitoria.activa:
            return False, "Esta monitoría ya está activa"
        
        monitoria.activa = True
        self.monitoria_repo.update(monitoria)
        
        return True, "Monitoría activada exitosamente"
    
    def rechazar_monitoria(self, monitoria_id: int) -> Tuple[bool, str]:
        """Rechaza una monitoría (solo decano)"""
        monitoria = self.monitoria_repo.get_by_id(monitoria_id)
        
        if not monitoria:
            return False, "Monitoría no encontrada"
        
        if monitoria.activa:
            return False, "No se puede rechazar: la monitoría ya está activa"
        
        self.monitoria_repo.delete(monitoria_id)
        return True, "Monitoría rechazada y eliminada"
    
    def get_monitoria_con_detalles(self, monitoria_id: int) -> Optional[Monitoria]:
        """Obtiene una monitoría con sus relaciones cargadas"""
        monitoria = self.monitoria_repo.get_by_id(monitoria_id)
        
        if monitoria:
            monitoria.materia = self.materia_repo.get_by_id(monitoria.materia_id)
            monitoria.profesor = self.user_repo.get_by_id(monitoria.profesor_id)
            if monitoria.monitor_estudiante_id:
                monitoria.monitor = self.user_repo.get_by_id(monitoria.monitor_estudiante_id)
        
        return monitoria


class PostulacionService:
    """Servicio para gestión de postulaciones"""
    
    def __init__(self, postulacion_repo: PostulacionRepository, 
                 monitoria_repo: MonitoriaRepository):
        self.postulacion_repo = postulacion_repo
        self.monitoria_repo = monitoria_repo
    
    def postular(self, estudiante_id: int, monitoria_id: int,
                 cv_filename: str, cedula_filename: str, 
                 photo_filename: str) -> Tuple[bool, str, Optional[Postulacion]]:
        """Crea una postulación"""
        # Validar que no sea monitor de otra monitoría
        monitorias_como_monitor = self.monitoria_repo.get_by_monitor(estudiante_id)
        if monitorias_como_monitor:
            return False, "No puedes postularte si ya eres monitor de otra monitoría", None
        
        # Validar que no se haya postulado antes
        if self.postulacion_repo.existe_postulacion(estudiante_id, monitoria_id):
            return False, "Ya tienes una postulación para esta monitoría", None
        
        # Validar que la monitoría esté activa
        monitoria = self.monitoria_repo.get_by_id(monitoria_id)
        if not monitoria or not monitoria.activa:
            return False, "La monitoría no está activa", None
        
        # Validar que no tenga monitor
        if monitoria.monitor_estudiante_id:
            return False, "Esta monitoría ya tiene un monitor asignado", None
        
        # Crear postulación
        postulacion = Postulacion(
            estudiante_id=estudiante_id,
            monitoria_id=monitoria_id,
            cv_filename=cv_filename,
            cedula_filename=cedula_filename,
            photo_filename=photo_filename,
            estado='pendiente'
        )
        
        postulacion = self.postulacion_repo.create(postulacion)
        return True, "Postulación enviada exitosamente", postulacion
    
    def aceptar_postulacion(self, postulacion_id: int) -> Tuple[bool, str]:
        """Acepta una postulación"""
        postulacion = self.postulacion_repo.get_by_id(postulacion_id)
        
        if not postulacion:
            return False, "Postulación no encontrada"
        
        if postulacion.estado != 'pendiente':
            return False, "Esta postulación ya fue procesada"
        
        # Actualizar postulación
        postulacion.estado = 'aceptado'
        self.postulacion_repo.update(postulacion)
        
        # Asignar monitor a la monitoría
        monitoria = self.monitoria_repo.get_by_id(postulacion.monitoria_id)
        if monitoria:
            monitoria.monitor_estudiante_id = postulacion.estudiante_id
            monitoria.activa = True
            self.monitoria_repo.update(monitoria)
        
        return True, "Postulación aceptada y monitor asignado"
    
    def rechazar_postulacion(self, postulacion_id: int) -> Tuple[bool, str]:
        """Rechaza una postulación"""
        postulacion = self.postulacion_repo.get_by_id(postulacion_id)
        
        if not postulacion:
            return False, "Postulación no encontrada"
        
        if postulacion.estado != 'pendiente':
            return False, "Esta postulación ya fue procesada"
        
        postulacion.estado = 'rechazado'
        self.postulacion_repo.update(postulacion)
        
        return True, "Postulación rechazada"


class AsistenciaService:
    """Servicio para gestión de asistencias"""
    
    def __init__(self, asistencia_repo: AsistenciaRepository, 
                 monitoria_repo: MonitoriaRepository):
        self.asistencia_repo = asistencia_repo
        self.monitoria_repo = monitoria_repo
    
    def subir_asistencia(self, monitoria_id: int, estudiante_id: int,
                        archivo: str, notas: Optional[str] = None) -> Tuple[bool, str]:
        """Sube una lista de asistencia"""
        monitoria = self.monitoria_repo.get_by_id(monitoria_id)
        
        if not monitoria:
            return False, "Monitoría no encontrada"
        
        if monitoria.monitor_estudiante_id != estudiante_id:
            return False, "No tienes permiso para subir asistencias a esta monitoría"
        
        # Crear asistencia
        asistencia = Asistencia(
            monitoria_id=monitoria_id,
            archivo=archivo,
            notas=notas
        )
        
        self.asistencia_repo.create(asistencia)
        
        # Sumar 2 horas
        monitoria.horas_completadas += 2
        self.monitoria_repo.update(monitoria)
        
        return True, "Lista subida exitosamente. Se han añadido 2 horas al progreso"


# ==================== INTERFAZ DE CONSOLA ====================

class ConsolaUI:
    """Interfaz de usuario por consola"""
    
    def __init__(self):
        self.db = Database()
        
        # Inicializar repositorios
        self.user_repo = UserRepository(self.db)
        self.materia_repo = MateriaRepository(self.db)
        self.monitoria_repo = MonitoriaRepository(self.db)
        self.postulacion_repo = PostulacionRepository(self.db)
        self.asistencia_repo = AsistenciaRepository(self.db)
        
        # Inicializar servicios
        self.auth_service = AuthService(self.user_repo)
        self.monitoria_service = MonitoriaService(
            self.monitoria_repo, self.materia_repo, self.user_repo
        )
        self.postulacion_service = PostulacionService(
            self.postulacion_repo, self.monitoria_repo
        )
        self.asistencia_service = AsistenciaService(
            self.asistencia_repo, self.monitoria_repo
        )
        
        self.current_user: Optional[User] = None
        self.uploads_dir = Path("uploads_consola")
        self.uploads_dir.mkdir(exist_ok=True)
    
    def limpiar_pantalla(self):
        """Limpia la pantalla"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def mostrar_titulo(self, titulo: str):
        """Muestra un título decorado"""
        print("\n" + "="*60)
        print(f"  {titulo}")
        print("="*60 + "\n")
    
    def pausar(self):
        """Pausa para que el usuario lea"""
        input("\nPresiona ENTER para continuar...")
    
    def obtener_opcion(self, mensaje: str, opciones: List[str]) -> str:
        """Obtiene una opción válida del usuario"""
        while True:
            print(f"\n{mensaje}")
            for i, opcion in enumerate(opciones, 1):
                print(f"  {i}. {opcion}")
            
            try:
                seleccion = int(input("\nSelecciona una opción: "))
                if 1 <= seleccion <= len(opciones):
                    return str(seleccion)
            except ValueError:
                pass
            
            print("❌ Opción inválida. Intenta de nuevo.")
    
    # ==================== AUTENTICACIÓN ====================
    
    def mostrar_menu_principal(self):
        """Muestra el menú principal"""
        while True:
            self.limpiar_pantalla()
            self.mostrar_titulo("SISTEMA DE GESTIÓN DE MONITORÍAS - UdeM")
            
            if self.current_user:
                print(f"👤 Usuario: {self.current_user.nombre}")
                print(f"📧 Email: {self.current_user.email}")
                print(f"🎭 Rol: {self.current_user.role.upper()}")
                
                if self.current_user.role == 'estudiante':
                    print(f"🎓 Carrera: {self.current_user.carrera}")
                    print(f"📚 Semestre: {self.current_user.semestre}")
                
                print("\n" + "-"*60)
                
                # Menú según rol
                if self.current_user.role == 'estudiante':
                    self.menu_estudiante()
                elif self.current_user.role == 'profesor':
                    self.menu_profesor()
                elif self.current_user.role == 'decano':
                    self.menu_decano()
            else:
                opcion = self.obtener_opcion(
                    "¿Qué deseas hacer?",
                    ["Iniciar sesión", "Registrarse", "Salir"]
                )
                
                if opcion == "1":
                    self.login()
                elif opcion == "2":
                    self.register()
                elif opcion == "3":
                    print("\n¡Hasta luego! 👋\n")
                    self.db.close()
                    break
    
    def login(self):
        """Proceso de inicio de sesión"""
        self.limpiar_pantalla()
        self.mostrar_titulo("INICIAR SESIÓN")
        
        email = input("📧 Email: ").strip()
        password = input("🔒 Contraseña: ").strip()
        
        exito, mensaje, user = self.auth_service.login(email, password)
        
        print(f"\n{mensaje}")
        
        if exito:
            self.current_user = user
            print("✅ Inicio de sesión exitoso")
        else:
            print("❌ Error al iniciar sesión")
        
        self.pausar()
    
    def register(self):
        """Proceso de registro"""
        self.limpiar_pantalla()
        self.mostrar_titulo("CREAR CUENTA")
        
        nombre = input("👤 Nombre completo: ").strip()
        email = input("📧 Email: ").strip()
        password = input("🔒 Contraseña: ").strip()
        
        print("\n🎭 Selecciona tu rol:")
        print("  1. Estudiante")
        print("  2. Profesor")
        print("  3. Decano")
        
        role_option = input("\nOpción: ").strip()
        
        role_map = {"1": "estudiante", "2": "profesor", "3": "decano"}
        role = role_map.get(role_option)
        
        if not role:
            print("❌ Rol inválido")
            self.pausar()
            return
        
        carrera = None
        semestre = None
        access_code = None
        
        if role == 'estudiante':
            carreras = [
                'Ingeniería de Sistemas', 'Ingeniería Industrial',
                'Ingeniería Civil', 'Ingeniería Electrónica',
                'Ingeniería Ambiental', 'Ingeniería Biomédica',
                'Ingeniería Energética'
            ]
            
            print("\n🎓 Carreras disponibles:")
            for i, c in enumerate(carreras, 1):
                print(f"  {i}. {c}")
            
            carrera_idx = int(input("\nSelecciona carrera: ")) - 1
            carrera = carreras[carrera_idx] if 0 <= carrera_idx < len(carreras) else carreras[0]
            
            semestre = int(input("📚 Semestre (1-10): ").strip())
        
        elif role in ('profesor', 'decano'):
            print(f"\n🔑 Ingresa el código de {role}:")
            if role == 'profesor':
                print("   Códigos válidos: PROF2024A, PROF2024B")
            else:
                print("   Código válido: DEC2024X")
            
            access_code = input("\nCódigo: ").strip()
        
        exito, mensaje, user = self.auth_service.register(
            nombre, email, password, role, carrera, semestre, access_code
        )
        
        print(f"\n{mensaje}")
        
        if exito:
            print("✅ Cuenta creada exitosamente. Ahora puedes iniciar sesión.")
        else:
            print("❌ Error al crear la cuenta")
        
        self.pausar()
    
    def logout(self):
        """Cierra sesión"""
        self.current_user = None
        print("\n✅ Sesión cerrada exitosamente")
        self.pausar()
    
    # ==================== MENÚ ESTUDIANTE ====================
    
    def menu_estudiante(self):
        """Menú del estudiante"""
        opcion = self.obtener_opcion(
            "MENÚ ESTUDIANTE",
            [
                "Ver monitorías disponibles",
                "Mis postulaciones",
                "Mis monitorías asignadas",
                "Cerrar sesión"
            ]
        )
        
        if opcion == "1":
            self.ver_monitorias_disponibles()
        elif opcion == "2":
            self.ver_mis_postulaciones()
        elif opcion == "3":
            self.ver_mis_monitorias_asignadas()
        elif opcion == "4":
            self.logout()
    
    def ver_monitorias_disponibles(self):
        """Muestra monitorías disponibles para postular"""
        self.limpiar_pantalla()
        self.mostrar_titulo("MONITORÍAS DISPONIBLES")
        
        # Verificar si ya es monitor
        es_monitor = bool(self.monitoria_repo.get_by_monitor(self.current_user.id))
        
        if es_monitor:
            print("ℹ️  Ya eres monitor de una monitoría, no puedes postularte a otras.")
            self.pausar()
            return
        
        # Obtener monitorías activas
        monitorias_activas = self.monitoria_repo.get_all_activas()
        
        # Filtrar aquellas sin monitor y a las que no se ha postulado
        postulaciones = self.postulacion_repo.get_by_estudiante(self.current_user.id)
        postulaciones_ids = [p.monitoria_id for p in postulaciones]
        
        disponibles = [
            m for m in monitorias_activas 
            if not m.monitor_estudiante_id and m.id not in postulaciones_ids
        ]
        
        if not disponibles:
            print("📭 No hay monitorías disponibles para postular.")
            self.pausar()
            return
        
        print(f"Encontradas {len(disponibles)} monitorías disponibles:\n")
        
        for i, m in enumerate(disponibles, 1):
            materia = self.materia_repo.get_by_id(m.materia_id)
            print(f"{i}. {materia.nombre}")
            print(f"   Horas requeridas: {m.horas_requeridas}")
            print(f"   Estado: Activa, sin monitor asignado")
            print()
        
        print("0. Volver")
        
        try:
            seleccion = int(input("\nSelecciona una monitoría para postular (0 para volver): "))
            
            if seleccion == 0:
                return
            
            if 1 <= seleccion <= len(disponibles):
                self.postular_monitoria(disponibles[seleccion - 1])
            else:
                print("❌ Opción inválida")
                self.pausar()
        except ValueError:
            print("❌ Entrada inválida")
            self.pausar()
    
    def postular_monitoria(self, monitoria: Monitoria):
        """Proceso de postulación a una monitoría"""
        self.limpiar_pantalla()
        materia = self.materia_repo.get_by_id(monitoria.materia_id)
        self.mostrar_titulo(f"POSTULAR A {materia.nombre}")
        
        print("📋 Debes proporcionar los siguientes archivos:\n")
        print("  1. CV (PDF)")
        print("  2. Cédula (PDF o PNG)")
        print("  3. Foto tipo documento (PNG/JPG)")
        print("\n💡 Simulación: Solo necesitas ingresar los nombres de archivo")
        
        cv = input("\n📄 Nombre del archivo CV (ej: cv.pdf): ").strip()
        cedula = input("🆔 Nombre del archivo Cédula (ej: cedula.pdf): ").strip()
        photo = input("📸 Nombre del archivo Foto (ej: foto.png): ").strip()
        
        if not (cv and cedula and photo):
            print("\n❌ Debes proporcionar todos los archivos")
            self.pausar()
            return
        
        # Simular guardado de archivos
        cv_path = self.uploads_dir / f"{self.current_user.id}_cv_{monitoria.id}_{cv}"
        cedula_path = self.uploads_dir / f"{self.current_user.id}_ced_{monitoria.id}_{cedula}"
        photo_path = self.uploads_dir / f"{self.current_user.id}_photo_{monitoria.id}_{photo}"
        
        # Crear archivos dummy
        for path in [cv_path, cedula_path, photo_path]:
            path.write_text(f"Archivo simulado creado el {datetime.datetime.now()}")
        
        exito, mensaje, postulacion = self.postulacion_service.postular(
            self.current_user.id,
            monitoria.id,
            str(cv_path),
            str(cedula_path),
            str(photo_path)
        )
        
        print(f"\n{mensaje}")
        
        if exito:
            print("✅ Postulación enviada exitosamente")
        else:
            print("❌ Error al enviar la postulación")
        
        self.pausar()
    
    def ver_mis_postulaciones(self):
        """Muestra las postulaciones del estudiante"""
        self.limpiar_pantalla()
        self.mostrar_titulo("MIS POSTULACIONES")
        
        postulaciones = self.postulacion_repo.get_by_estudiante(self.current_user.id)
        
        if not postulaciones:
            print("📭 Aún no has postulado a ninguna monitoría.")
            self.pausar()
            return
        
        print(f"Tienes {len(postulaciones)} postulación(es):\n")
        
        for i, p in enumerate(postulaciones, 1):
            monitoria = self.monitoria_repo.get_by_id(p.monitoria_id)
            materia = self.materia_repo.get_by_id(monitoria.materia_id)
            
            estado_emoji = {
                'pendiente': '⏳',
                'aceptado': '✅',
                'rechazado': '❌'
            }
            
            print(f"{i}. {materia.nombre}")
            print(f"   Estado: {estado_emoji.get(p.estado, '❓')} {p.estado.upper()}")
            print()
        
        self.pausar()
    
    def ver_mis_monitorias_asignadas(self):
        """Muestra las monitorías donde el estudiante es monitor"""
        self.limpiar_pantalla()
        self.mostrar_titulo("MIS MONITORÍAS ASIGNADAS")
        
        mis_monitorias = self.monitoria_repo.get_by_monitor(self.current_user.id)
        
        if not mis_monitorias:
            print("📭 No tienes monitorías asignadas.")
            print("💡 Postúlate a una monitoría disponible para comenzar.")
            self.pausar()
            return
        
        print(f"Eres monitor de {len(mis_monitorias)} monitoría(s):\n")
        
        for i, m in enumerate(mis_monitorias, 1):
            materia = self.materia_repo.get_by_id(m.materia_id)
            porcentaje = int((m.horas_completadas / m.horas_requeridas) * 100)
            
            print(f"{i}. {materia.nombre}")
            print(f"   Progreso: {m.horas_completadas}/{m.horas_requeridas} horas ({porcentaje}%)")
            print(f"   Barra: [{'='*int(porcentaje/5)}{' '*(20-int(porcentaje/5))}]")
            print()
        
        print("0. Volver")
        
        try:
            seleccion = int(input("\nSelecciona una monitoría para gestionar (0 para volver): "))
            
            if seleccion == 0:
                return
            
            if 1 <= seleccion <= len(mis_monitorias):
                self.gestionar_monitoria_estudiante(mis_monitorias[seleccion - 1])
            else:
                print("❌ Opción inválida")
                self.pausar()
        except ValueError:
            print("❌ Entrada inválida")
            self.pausar()
    
    def gestionar_monitoria_estudiante(self, monitoria: Monitoria):
        """Gestiona una monitoría como estudiante"""
        while True:
            self.limpiar_pantalla()
            materia = self.materia_repo.get_by_id(monitoria.materia_id)
            self.mostrar_titulo(f"GESTIONAR: {materia.nombre}")
            
            porcentaje = int((monitoria.horas_completadas / monitoria.horas_requeridas) * 100)
            print(f"📊 Progreso: {monitoria.horas_completadas}/{monitoria.horas_requeridas} horas ({porcentaje}%)")
            print(f"   Barra: [{'='*int(porcentaje/5)}{' '*(20-int(porcentaje/5))}]")
            print("\n💡 Cada formato de asistencia suma 2 horas")
            
            opcion = self.obtener_opcion(
                "\n¿Qué deseas hacer?",
                ["Subir lista de asistencia", "Ver historial de asistencias", "Volver"]
            )
            
            if opcion == "1":
                self.subir_asistencia(monitoria)
                # Recargar monitoría para actualizar datos
                monitoria = self.monitoria_repo.get_by_id(monitoria.id)
            elif opcion == "2":
                self.ver_historial_asistencias(monitoria)
            elif opcion == "3":
                break
    
    def subir_asistencia(self, monitoria: Monitoria):
        """Sube una lista de asistencia"""
        self.limpiar_pantalla()
        self.mostrar_titulo("SUBIR LISTA DE ASISTENCIA")
        
        print("📋 Formatos aceptados: PDF, CSV, Excel")
        print("💡 Simulación: Solo ingresa el nombre del archivo\n")
        
        archivo = input("📄 Nombre del archivo (ej: asistencia.pdf): ").strip()
        
        if not archivo:
            print("\n❌ Debes proporcionar un archivo")
            self.pausar()
            return
        
        notas = input("📝 Notas adicionales (opcional): ").strip() or None
        
        # Simular guardado de archivo
        archivo_path = self.uploads_dir / f"{self.current_user.id}_asist_{monitoria.id}_{archivo}"
        archivo_path.write_text(f"Lista de asistencia simulada - {datetime.datetime.now()}")
        
        exito, mensaje = self.asistencia_service.subir_asistencia(
            monitoria.id,
            self.current_user.id,
            str(archivo_path),
            notas
        )
        
        print(f"\n{mensaje}")
        
        if exito:
            print("✅ Lista subida exitosamente (+2 horas)")
        else:
            print("❌ Error al subir la lista")
        
        self.pausar()
    
    def ver_historial_asistencias(self, monitoria: Monitoria):
        """Muestra el historial de asistencias"""
        self.limpiar_pantalla()
        materia = self.materia_repo.get_by_id(monitoria.materia_id)
        self.mostrar_titulo(f"HISTORIAL DE ASISTENCIAS: {materia.nombre}")
        
        asistencias = self.asistencia_repo.get_by_monitoria(monitoria.id)
        
        if not asistencias:
            print("📭 No hay asistencias registradas.")
            self.pausar()
            return
        
        print(f"Total de registros: {len(asistencias)}\n")
        
        for i, a in enumerate(asistencias, 1):
            print(f"{i}. Archivo: {Path(a.archivo).name}")
            print(f"   Fecha subida: {a.fecha_subida.strftime('%d/%m/%Y %H:%M')}")
            if a.notas:
                print(f"   Notas: {a.notas}")
            print()
        
        self.pausar()
    
    # ==================== MENÚ PROFESOR ====================
    
    def menu_profesor(self):
        """Menú del profesor"""
        opcion = self.obtener_opcion(
            "MENÚ PROFESOR",
            [
                "Ver postulaciones pendientes",
                "Crear solicitud de monitoría",
                "Mis solicitudes pendientes",
                "Monitoreo de monitorías activas",
                "Cerrar sesión"
            ]
        )
        
        if opcion == "1":
            self.ver_postulaciones_pendientes()
        elif opcion == "2":
            self.crear_solicitud_monitoria()
        elif opcion == "3":
            self.ver_mis_solicitudes_pendientes()
        elif opcion == "4":
            self.monitoreo_profesor()
        elif opcion == "5":
            self.logout()
    
    def ver_postulaciones_pendientes(self):
        """Muestra postulaciones pendientes a las monitorías del profesor"""
        self.limpiar_pantalla()
        self.mostrar_titulo("POSTULACIONES PENDIENTES")
        
        # Obtener monitorías del profesor
        mis_monitorias = self.monitoria_repo.get_by_profesor(self.current_user.id)
        
        # Obtener postulaciones pendientes
        postulaciones_pendientes = []
        for m in mis_monitorias:
            posts = self.postulacion_repo.get_by_monitoria(m.id, 'pendiente')
            for p in posts:
                p.monitoria = m
                p.estudiante = self.user_repo.get_by_id(p.estudiante_id)
                postulaciones_pendientes.append(p)
        
        if not postulaciones_pendientes:
            print("📭 No hay postulaciones pendientes.")
            self.pausar()
            return
        
        print(f"Tienes {len(postulaciones_pendientes)} postulación(es) pendiente(s):\n")
        
        for i, p in enumerate(postulaciones_pendientes, 1):
            materia = self.materia_repo.get_by_id(p.monitoria.materia_id)
            print(f"{i}. Estudiante: {p.estudiante.nombre}")
            print(f"   Email: {p.estudiante.email}")
            print(f"   Carrera: {p.estudiante.carrera} - Semestre {p.estudiante.semestre}")
            print(f"   Monitoría: {materia.nombre}")
            print()
        
        print("0. Volver")
        
        try:
            seleccion = int(input("\nSelecciona una postulación para decidir (0 para volver): "))
            
            if seleccion == 0:
                return
            
            if 1 <= seleccion <= len(postulaciones_pendientes):
                self.decidir_postulacion(postulaciones_pendientes[seleccion - 1])
            else:
                print("❌ Opción inválida")
                self.pausar()
        except ValueError:
            print("❌ Entrada inválida")
            self.pausar()
    
    def decidir_postulacion(self, postulacion: Postulacion):
        """Decide sobre una postulación"""
        self.limpiar_pantalla()
        materia = self.materia_repo.get_by_id(postulacion.monitoria.materia_id)
        self.mostrar_titulo(f"DECIDIR POSTULACIÓN")
        
        print(f"👤 Estudiante: {postulacion.estudiante.nombre}")
        print(f"📧 Email: {postulacion.estudiante.email}")
        print(f"🎓 Carrera: {postulacion.estudiante.carrera}")
        print(f"📚 Semestre: {postulacion.estudiante.semestre}")
        print(f"📖 Monitoría: {materia.nombre}")
        
        opcion = self.obtener_opcion(
            "\n¿Qué deseas hacer?",
            ["✅ Aceptar postulación", "❌ Rechazar postulación", "Volver"]
        )
        
        if opcion == "1":
            exito, mensaje = self.postulacion_service.aceptar_postulacion(postulacion.id)
            print(f"\n{mensaje}")
            if exito:
                print("✅ Postulación aceptada y monitor asignado")
            self.pausar()
        elif opcion == "2":
            exito, mensaje = self.postulacion_service.rechazar_postulacion(postulacion.id)
            print(f"\n{mensaje}")
            if exito:
                print("✅ Postulación rechazada")
            self.pausar()
    
    def crear_solicitud_monitoria(self):
        """Crea una solicitud de monitoría"""
        self.limpiar_pantalla()
        self.mostrar_titulo("CREAR SOLICITUD DE MONITORÍA")
        
        # Obtener materias disponibles
        todas_materias = self.materia_repo.get_all()
        monitorias_activas = self.monitoria_repo.get_all_activas()
        materias_ocupadas = [m.materia_id for m in monitorias_activas]
        
        disponibles = [m for m in todas_materias if m.id not in materias_ocupadas]
        
        if not disponibles:
            print("❌ No hay materias disponibles. Todas tienen monitorías activas.")
            self.pausar()
            return
        
        print("📚 Materias disponibles:\n")
        for i, m in enumerate(disponibles, 1):
            print(f"  {i}. {m.nombre}")
        
        print("\n0. Cancelar")
        
        try:
            seleccion = int(input("\nSelecciona una materia: "))
            
            if seleccion == 0:
                return
            
            if not (1 <= seleccion <= len(disponibles)):
                print("❌ Opción inválida")
                self.pausar()
                return
            
            materia_seleccionada = disponibles[seleccion - 1]
            
            print("\n⏰ Horas requeridas:")
            print("  1. 20 horas")
            print("  2. 30 horas")
            print("  3. 40 horas")
            
            horas_option = input("\nSelecciona: ").strip()
            horas_map = {"1": 20, "2": 30, "3": 40}
            horas = horas_map.get(horas_option, 20)
            
            doc = input("\n📄 Nombre del documento PDF (opcional, ENTER para omitir): ").strip()
            doc_filename = None
            
            if doc:
                doc_path = self.uploads_dir / f"sol_{self.current_user.id}_{materia_seleccionada.id}_{doc}"
                doc_path.write_text(f"Documento de solicitud simulado - {datetime.datetime.now()}")
                doc_filename = str(doc_path)
            
            exito, mensaje, monitoria = self.monitoria_service.crear_solicitud(
                self.current_user.id,
                materia_seleccionada.id,
                horas,
                doc_filename
            )
            
            print(f"\n{mensaje}")
            
            if exito:
                print("✅ Solicitud creada. Espera aprobación del decano.")
            else:
                print("❌ Error al crear la solicitud")
            
            self.pausar()
            
        except ValueError:
            print("❌ Entrada inválida")
            self.pausar()
    
    def ver_mis_solicitudes_pendientes(self):
        """Muestra solicitudes pendientes del profesor"""
        self.limpiar_pantalla()
        self.mostrar_titulo("MIS SOLICITUDES PENDIENTES")
        
        solicitudes = self.monitoria_repo.get_by_profesor(self.current_user.id, activa=False)
        
        if not solicitudes:
            print("📭 No tienes solicitudes pendientes.")
            self.pausar()
            return
        
        print(f"Tienes {len(solicitudes)} solicitud(es) pendiente(s):\n")
        
        for i, s in enumerate(solicitudes, 1):
            materia = self.materia_repo.get_by_id(s.materia_id)
            print(f"{i}. {materia.nombre}")
            print(f"   Horas requeridas: {s.horas_requeridas}")
            print(f"   Estado: ⏳ Pendiente de aprobación")
            if s.doc_filename:
                print(f"   Documento: {Path(s.doc_filename).name}")
            print()
        
        self.pausar()
    
    def monitoreo_profesor(self):
        """Monitoreo de monitorías activas del profesor"""
        self.limpiar_pantalla()
        self.mostrar_titulo("MONITOREO DE MONITORÍAS ACTIVAS")
        
        monitorias_activas = self.monitoria_repo.get_by_profesor(self.current_user.id, activa=True)
        
        if not monitorias_activas:
            print("📭 No tienes monitorías activas.")
            self.pausar()
            return
        
        print(f"Tienes {len(monitorias_activas)} monitoría(s) activa(s):\n")
        
        for i, m in enumerate(monitorias_activas, 1):
            materia = self.materia_repo.get_by_id(m.materia_id)
            monitor = self.user_repo.get_by_id(m.monitor_estudiante_id) if m.monitor_estudiante_id else None
            porcentaje = int((m.horas_completadas / m.horas_requeridas) * 100)
            
            print(f"{i}. {materia.nombre}")
            
            if monitor:
                print(f"   Monitor: {monitor.nombre} ({monitor.email})")
            else:
                print(f"   Monitor: ⚠️  Sin asignar")
            
            print(f"   Progreso: {m.horas_completadas}/{m.horas_requeridas} horas ({porcentaje}%)")
            print(f"   Barra: [{'='*int(porcentaje/5)}{' '*(20-int(porcentaje/5))}]")
            print()
        
        print("0. Volver")
        
        try:
            seleccion = int(input("\nSelecciona una monitoría para ver detalles (0 para volver): "))
            
            if seleccion == 0:
                return
            
            if 1 <= seleccion <= len(monitorias_activas):
                self.ver_detalles_monitoria_profesor(monitorias_activas[seleccion - 1])
            else:
                print("❌ Opción inválida")
                self.pausar()
        except ValueError:
            print("❌ Entrada inválida")
            self.pausar()
    
    def ver_detalles_monitoria_profesor(self, monitoria: Monitoria):
        """Ver detalles de una monitoría como profesor"""
        self.limpiar_pantalla()
        materia = self.materia_repo.get_by_id(monitoria.materia_id)
        monitor = self.user_repo.get_by_id(monitoria.monitor_estudiante_id) if monitoria.monitor_estudiante_id else None
        
        self.mostrar_titulo(f"DETALLES: {materia.nombre}")
        
        print(f"📖 Materia: {materia.nombre}")
        
        if monitor:
            print(f"👤 Monitor: {monitor.nombre}")
            print(f"📧 Email: {monitor.email}")
            print(f"🎓 Carrera: {monitor.carrera}")
            print(f"📚 Semestre: {monitor.semestre}")
        else:
            print(f"👤 Monitor: ⚠️  Sin asignar")
        
        porcentaje = int((monitoria.horas_completadas / monitoria.horas_requeridas) * 100)
        print(f"\n📊 Progreso: {monitoria.horas_completadas}/{monitoria.horas_requeridas} horas ({porcentaje}%)")
        print(f"   Barra: [{'='*int(porcentaje/5)}{' '*(20-int(porcentaje/5))}]")
        
        # Mostrar asistencias
        asistencias = self.asistencia_repo.get_by_monitoria(monitoria.id)
        print(f"\n📋 Asistencias registradas: {len(asistencias)}")
        
        if asistencias:
            print("\n   Últimas 5 asistencias:")
            for a in asistencias[:5]:
                print(f"   • {a.fecha_subida.strftime('%d/%m/%Y %H:%M')} - {Path(a.archivo).name}")
        
        self.pausar()
    
    # ==================== MENÚ DECANO ====================
    
    def menu_decano(self):
        """Menú del decano"""
        opcion = self.obtener_opcion(
            "MENÚ DECANO",
            [
                "Ver solicitudes pendientes",
                "Monitoreo de monitorías activas",
                "Cerrar sesión"
            ]
        )
        
        if opcion == "1":
            self.ver_solicitudes_pendientes_decano()
        elif opcion == "2":
            self.monitoreo_decano()
        elif opcion == "3":
            self.logout()
    
    def ver_solicitudes_pendientes_decano(self):
        """Muestra solicitudes pendientes de aprobación"""
        self.limpiar_pantalla()
        self.mostrar_titulo("SOLICITUDES PENDIENTES DE APROBACIÓN")
        
        pendientes = self.monitoria_repo.get_pendientes()
        
        if not pendientes:
            print("✅ No hay solicitudes pendientes.")
            self.pausar()
            return
        
        print(f"Hay {len(pendientes)} solicitud(es) pendiente(s):\n")
        
        for i, s in enumerate(pendientes, 1):
            materia = self.materia_repo.get_by_id(s.materia_id)
            profesor = self.user_repo.get_by_id(s.profesor_id)
            
            print(f"{i}. {materia.nombre}")
            print(f"   Profesor: {profesor.nombre} ({profesor.email})")
            print(f"   Horas requeridas: {s.horas_requeridas}")
            if s.doc_filename:
                print(f"   Documento: {Path(s.doc_filename).name}")
            print()
        
        print("0. Volver")
        
        try:
            seleccion = int(input("\nSelecciona una solicitud para decidir (0 para volver): "))
            
            if seleccion == 0:
                return
            
            if 1 <= seleccion <= len(pendientes):
                self.decidir_solicitud_decano(pendientes[seleccion - 1])
            else:
                print("❌ Opción inválida")
                self.pausar()
        except ValueError:
            print("❌ Entrada inválida")
            self.pausar()
    
    def decidir_solicitud_decano(self, monitoria: Monitoria):
        """Decide sobre una solicitud de monitoría"""
        self.limpiar_pantalla()
        materia = self.materia_repo.get_by_id(monitoria.materia_id)
        profesor = self.user_repo.get_by_id(monitoria.profesor_id)
        
        self.mostrar_titulo("DECIDIR SOLICITUD")
        
        print(f"📖 Materia: {materia.nombre}")
        print(f"👨‍🏫 Profesor: {profesor.nombre} ({profesor.email})")
        print(f"⏰ Horas requeridas: {monitoria.horas_requeridas}")
        
        if monitoria.doc_filename:
            print(f"📄 Documento: {Path(monitoria.doc_filename).name}")
        
        opcion = self.obtener_opcion(
            "\n¿Qué deseas hacer?",
            ["✅ Aceptar solicitud", "❌ Rechazar solicitud", "Volver"]
        )
        
        if opcion == "1":
            exito, mensaje = self.monitoria_service.aprobar_monitoria(monitoria.id)
            print(f"\n{mensaje}")
            if exito:
                print("✅ Monitoría activada exitosamente")
            self.pausar()
        elif opcion == "2":
            exito, mensaje = self.monitoria_service.rechazar_monitoria(monitoria.id)
            print(f"\n{mensaje}")
            if exito:
                print("✅ Monitoría rechazada y eliminada")
            self.pausar()
    
    def monitoreo_decano(self):
        """Monitoreo de todas las monitorías activas"""
        self.limpiar_pantalla()
        self.mostrar_titulo("MONITOREO DE MONITORÍAS ACTIVAS")
        
        monitorias_activas = self.monitoria_repo.get_all_activas()
        
        if not monitorias_activas:
            print("📭 No hay monitorías activas.")
            self.pausar()
            return
        
        print(f"Hay {len(monitorias_activas)} monitoría(s) activa(s) en el sistema:\n")
        
        for i, m in enumerate(monitorias_activas, 1):
            materia = self.materia_repo.get_by_id(m.materia_id)
            profesor = self.user_repo.get_by_id(m.profesor_id)
            monitor = self.user_repo.get_by_id(m.monitor_estudiante_id) if m.monitor_estudiante_id else None
            porcentaje = int((m.horas_completadas / m.horas_requeridas) * 100)
            
            print(f"{i}. {materia.nombre}")
            print(f"   Profesor: {profesor.nombre}")
            
            if monitor:
                print(f"   Monitor: {monitor.nombre} ({monitor.email})")
            else:
                print(f"   Monitor: ⚠️  Sin asignar")
            
            print(f"   Progreso: {m.horas_completadas}/{m.horas_requeridas} horas ({porcentaje}%)")
            print(f"   Barra: [{'='*int(porcentaje/5)}{' '*(20-int(porcentaje/5))}]")
            print()
        
        print("0. Volver")
        
        try:
            seleccion = int(input("\nSelecciona una monitoría para ver detalles (0 para volver): "))
            
            if seleccion == 0:
                return
            
            if 1 <= seleccion <= len(monitorias_activas):
                self.ver_detalles_monitoria_decano(monitorias_activas[seleccion - 1])
            else:
                print("❌ Opción inválida")
                self.pausar()
        except ValueError:
            print("❌ Entrada inválida")
            self.pausar()
    
    def ver_detalles_monitoria_decano(self, monitoria: Monitoria):
        """Ver detalles de una monitoría como decano"""
        self.limpiar_pantalla()
        materia = self.materia_repo.get_by_id(monitoria.materia_id)
        profesor = self.user_repo.get_by_id(monitoria.profesor_id)
        monitor = self.user_repo.get_by_id(monitoria.monitor_estudiante_id) if monitoria.monitor_estudiante_id else None
        
        self.mostrar_titulo(f"DETALLES: {materia.nombre}")
        
        print(f"📖 Materia: {materia.nombre}")
        print(f"👨‍🏫 Profesor: {profesor.nombre} ({profesor.email})")
        
        if monitor:
            print(f"👤 Monitor: {monitor.nombre}")
            print(f"📧 Email: {monitor.email}")
            print(f"🎓 Carrera: {monitor.carrera}")
            print(f"📚 Semestre: {monitor.semestre}")
        else:
            print(f"👤 Monitor: ⚠️  Sin asignar")
        
        porcentaje = int((monitoria.horas_completadas / monitoria.horas_requeridas) * 100)
        print(f"\n📊 Progreso: {monitoria.horas_completadas}/{monitoria.horas_requeridas} horas ({porcentaje}%)")
        print(f"   Barra: [{'='*int(porcentaje/5)}{' '*(20-int(porcentaje/5))}]")
        
        # Mostrar asistencias
        asistencias = self.asistencia_repo.get_by_monitoria(monitoria.id)
        print(f"\n📋 Asistencias registradas: {len(asistencias)}")
        
        if asistencias:
            print("\n   Detalle de asistencias:")
            for idx, a in enumerate(asistencias, 1):
                print(f"\n   {idx}. Archivo: {Path(a.archivo).name}")
                print(f"      Fecha de subida: {a.fecha_subida.strftime('%d/%m/%Y %H:%M:%S')}")
                if a.notas:
                    print(f"      Notas: {a.notas}")
        
        self.pausar()


# ==================== FUNCIONES DE PRUEBA ====================

def ejecutar_pruebas_completas():
    """Ejecuta pruebas exhaustivas del sistema"""
    print("\n" + "="*60)
    print("  EJECUTANDO PRUEBAS DEL SISTEMA")
    print("="*60 + "\n")
    
    # Crear instancia de base de datos de prueba
    test_db = Database("test_monitorias.db")
    
    # Inicializar repositorios
    user_repo = UserRepository(test_db)
    materia_repo = MateriaRepository(test_db)
    monitoria_repo = MonitoriaRepository(test_db)
    postulacion_repo = PostulacionRepository(test_db)
    asistencia_repo = AsistenciaRepository(test_db)
    
    # Inicializar servicios
    auth_service = AuthService(user_repo)
    monitoria_service = MonitoriaService(monitoria_repo, materia_repo, user_repo)
    postulacion_service = PostulacionService(postulacion_repo, monitoria_repo)
    asistencia_service = AsistenciaService(asistencia_repo, monitoria_repo)
    
    print("✓ Base de datos y repositorios inicializados\n")
    
    # ===== PRUEBA 1: Registro de usuarios =====
    print("PRUEBA 1: Registro de usuarios")
    print("-" * 40)
    
    # Registrar estudiante
    exito, msg, estudiante1 = auth_service.register(
        "Juan Pérez", "juan@udem.edu", "pass123", "estudiante",
        carrera="Ingeniería de Sistemas", semestre=5
    )
    print(f"{'✅' if exito else '❌'} Registrar estudiante: {msg}")
    assert exito, "Fallo al registrar estudiante"
    
    # Registrar otro estudiante
    exito, msg, estudiante2 = auth_service.register(
        "María García", "maria@udem.edu", "pass123", "estudiante",
        carrera="Ingeniería Industrial", semestre=6
    )
    print(f"{'✅' if exito else '❌'} Registrar segundo estudiante: {msg}")
    assert exito, "Fallo al registrar segundo estudiante"
    
    # Registrar profesor
    exito, msg, profesor1 = auth_service.register(
        "Dr. Carlos López", "carlos@udem.edu", "prof123", "profesor",
        access_code="PROF2024A"
    )
    print(f"{'✅' if exito else '❌'} Registrar profesor: {msg}")
    assert exito, "Fallo al registrar profesor"
    
    # Registrar decano
    exito, msg, decano1 = auth_service.register(
        "Dr. Ana Martínez", "ana@udem.edu", "dec123", "decano",
        access_code="DEC2024X"
    )
    print(f"{'✅' if exito else '❌'} Registrar decano: {msg}")
    assert exito, "Fallo al registrar decano"
    
    # Intentar registro duplicado
    exito, msg, _ = auth_service.register(
        "Juan Pérez", "juan@udem.edu", "pass123", "estudiante"
    )
    print(f"{'✅' if not exito else '❌'} Validar email duplicado: {msg}")
    assert not exito, "Debería rechazar email duplicado"
    
    # Intentar registro con código inválido
    exito, msg, _ = auth_service.register(
        "Profesor Falso", "falso@udem.edu", "pass", "profesor",
        access_code="CODIGO_MALO"
    )
    print(f"{'✅' if not exito else '❌'} Validar código profesor inválido: {msg}")
    assert not exito, "Debería rechazar código inválido"
    
    print("\n")
    
    # ===== PRUEBA 2: Login =====
    print("PRUEBA 2: Login")
    print("-" * 40)
    
    exito, msg, user = auth_service.login("juan@udem.edu", "pass123")
    print(f"{'✅' if exito else '❌'} Login exitoso: {msg}")
    assert exito and user.id == estudiante1.id, "Fallo en login"
    
    exito, msg, user = auth_service.login("juan@udem.edu", "wrong_pass")
    print(f"{'✅' if not exito else '❌'} Login con contraseña incorrecta: {msg}")
    assert not exito, "Debería rechazar contraseña incorrecta"
    
    exito, msg, user = auth_service.login("noexiste@udem.edu", "pass123")
    print(f"{'✅' if not exito else '❌'} Login con usuario inexistente: {msg}")
    assert not exito, "Debería rechazar usuario inexistente"
    
    print("\n")
    
    # ===== PRUEBA 3: Creación de solicitudes de monitoría =====
    print("PRUEBA 3: Solicitudes de monitoría")
    print("-" * 40)
    
    materias = materia_repo.get_all()
    materia_mate = next(m for m in materias if "Matemáticas" in m.nombre)
    materia_fisica = next(m for m in materias if "Física" in m.nombre)
    
    exito, msg, monitoria1 = monitoria_service.crear_solicitud(
        profesor1.id, materia_mate.id, 20
    )
    print(f"{'✅' if exito else '❌'} Crear solicitud de monitoría: {msg}")
    assert exito, "Fallo al crear solicitud"
    
    exito, msg, monitoria2 = monitoria_service.crear_solicitud(
        profesor1.id, materia_fisica.id, 30
    )
    print(f"{'✅' if exito else '❌'} Crear segunda solicitud: {msg}")
    assert exito, "Fallo al crear segunda solicitud"
    
    print("\n")
    
    # ===== PRUEBA 4: Aprobación/rechazo por decano =====
    print("PRUEBA 4: Decisiones del decano")
    print("-" * 40)
    
    exito, msg = monitoria_service.aprobar_monitoria(monitoria1.id)
    print(f"{'✅' if exito else '❌'} Aprobar monitoría: {msg}")
    assert exito, "Fallo al aprobar monitoría"
    
    # Verificar que está activa
    mon_actualizada = monitoria_repo.get_by_id(monitoria1.id)
    print(f"{'✅' if mon_actualizada.activa else '❌'} Verificar que monitoría está activa")
    assert mon_actualizada.activa, "Monitoría debería estar activa"
    
    # Rechazar segunda monitoría
    exito, msg = monitoria_service.rechazar_monitoria(monitoria2.id)
    print(f"{'✅' if exito else '❌'} Rechazar monitoría: {msg}")
    assert exito, "Fallo al rechazar monitoría"
    
    # Verificar que fue eliminada
    mon_eliminada = monitoria_repo.get_by_id(monitoria2.id)
    print(f"{'✅' if mon_eliminada is None else '❌'} Verificar que monitoría fue eliminada")
    assert mon_eliminada is None, "Monitoría debería estar eliminada"
    
    print("\n")
    
    # ===== PRUEBA 5: Postulaciones =====
    print("PRUEBA 5: Postulaciones de estudiantes")
    print("-" * 40)
    
    exito, msg, post1 = postulacion_service.postular(
        estudiante1.id, monitoria1.id,
        "cv_juan.pdf", "cedula_juan.pdf", "foto_juan.png"
    )
    print(f"{'✅' if exito else '❌'} Postulación de estudiante 1: {msg}")
    assert exito, "Fallo al crear postulación"
    
    # Intentar postularse nuevamente
    exito, msg, _ = postulacion_service.postular(
        estudiante1.id, monitoria1.id,
        "cv_juan.pdf", "cedula_juan.pdf", "foto_juan.png"
    )
    print(f"{'✅' if not exito else '❌'} Validar postulación duplicada: {msg}")
    assert not exito, "Debería rechazar postulación duplicada"
    
    # Segunda postulación de otro estudiante
    exito, msg, post2 = postulacion_service.postular(
        estudiante2.id, monitoria1.id,
        "cv_maria.pdf", "cedula_maria.pdf", "foto_maria.png"
    )
    print(f"{'✅' if exito else '❌'} Postulación de estudiante 2: {msg}")
    assert exito, "Fallo al crear segunda postulación"
    
    print("\n")
    
    # ===== PRUEBA 6: Aceptar/rechazar postulaciones =====
    print("PRUEBA 6: Decisiones sobre postulaciones")
    print("-" * 40)
    
    # Rechazar primera postulación
    exito, msg = postulacion_service.rechazar_postulacion(post1.id)
    print(f"{'✅' if exito else '❌'} Rechazar postulación 1: {msg}")
    assert exito, "Fallo al rechazar postulación"
    
    # Aceptar segunda postulación
    exito, msg = postulacion_service.aceptar_postulacion(post2.id)
    print(f"{'✅' if exito else '❌'} Aceptar postulación 2: {msg}")
    assert exito, "Fallo al aceptar postulación"
    
    # Verificar que el monitor fue asignado
    mon_con_monitor = monitoria_repo.get_by_id(monitoria1.id)
    print(f"{'✅' if mon_con_monitor.monitor_estudiante_id == estudiante2.id else '❌'} Verificar asignación de monitor")
    assert mon_con_monitor.monitor_estudiante_id == estudiante2.id, "Monitor no fue asignado correctamente"
    
    # Intentar volver a procesar postulación
    exito, msg = postulacion_service.aceptar_postulacion(post2.id)
    print(f"{'✅' if not exito else '❌'} Validar postulación ya procesada: {msg}")
    assert not exito, "No debería poder procesar postulación dos veces"
    
    # Intentar que estudiante1 se postule ahora que estudiante2 es monitor
    exito, msg, _ = postulacion_service.postular(
        estudiante1.id, monitoria1.id,
        "cv_juan.pdf", "cedula_juan.pdf", "foto_juan.png"
    )
    print(f"{'✅' if not exito else '❌'} Validar postulación a monitoría con monitor: {msg}")
    assert not exito, "No debería poder postularse a monitoría con monitor asignado"
    
    print("\n")
    
    # ===== PRUEBA 7: Subir asistencias =====
    print("PRUEBA 7: Subir asistencias")
    print("-" * 40)
    
    # Verificar horas iniciales
    print(f"   Horas iniciales: {mon_con_monitor.horas_completadas}/{mon_con_monitor.horas_requeridas}")
    
    # Subir primera asistencia
    exito, msg = asistencia_service.subir_asistencia(
        monitoria1.id, estudiante2.id, "asistencia1.pdf", "Primera sesión"
    )
    print(f"{'✅' if exito else '❌'} Subir asistencia 1: {msg}")
    assert exito, "Fallo al subir asistencia"
    
    # Verificar que se sumaron 2 horas
    mon_actualizada = monitoria_repo.get_by_id(monitoria1.id)
    print(f"{'✅' if mon_actualizada.horas_completadas == 2 else '❌'} Verificar suma de 2 horas (actual: {mon_actualizada.horas_completadas})")
    assert mon_actualizada.horas_completadas == 2, "Debería tener 2 horas"
    
    # Subir más asistencias
    for i in range(2, 6):
        exito, msg = asistencia_service.subir_asistencia(
            monitoria1.id, estudiante2.id, f"asistencia{i}.pdf", f"Sesión {i}"
        )
        print(f"{'✅' if exito else '❌'} Subir asistencia {i}: {msg}")
        assert exito, f"Fallo al subir asistencia {i}"
    
    # Verificar horas finales
    mon_final = monitoria_repo.get_by_id(monitoria1.id)
    horas_esperadas = 2 * 5  # 5 asistencias × 2 horas
    print(f"{'✅' if mon_final.horas_completadas == horas_esperadas else '❌'} Verificar horas totales: {mon_final.horas_completadas}/{mon_final.horas_requeridas}")
    assert mon_final.horas_completadas == horas_esperadas, f"Debería tener {horas_esperadas} horas"
    
    # Intentar que estudiante1 suba asistencia (no es el monitor)
    exito, msg = asistencia_service.subir_asistencia(
        monitoria1.id, estudiante1.id, "asistencia_falsa.pdf"
    )
    print(f"{'✅' if not exito else '❌'} Validar permiso para subir asistencia: {msg}")
    assert not exito, "Solo el monitor debería poder subir asistencias"
    
    print("\n")
    
    # ===== PRUEBA 8: Consultas y relaciones =====
    print("PRUEBA 8: Consultas complejas")
    print("-" * 40)
    
    # Obtener monitorías activas
    activas = monitoria_repo.get_all_activas()
    print(f"{'✅'} Monitorías activas: {len(activas)}")
    assert len(activas) == 1, "Debería haber 1 monitoría activa"
    
    # Obtener postulaciones del estudiante1
    posts_est1 = postulacion_repo.get_by_estudiante(estudiante1.id)
    print(f"{'✅'} Postulaciones de estudiante 1: {len(posts_est1)}")
    assert len(posts_est1) == 1, "Estudiante 1 debería tener 1 postulación"
    
    # Obtener asistencias de la monitoría
    asistencias = asistencia_repo.get_by_monitoria(monitoria1.id)
    print(f"{'✅'} Asistencias registradas: {len(asistencias)}")
    assert len(asistencias) == 5, "Debería haber 5 asistencias"
    
    # Obtener monitorías donde estudiante2 es monitor
    mon_como_monitor = monitoria_repo.get_by_monitor(estudiante2.id)
    print(f"{'✅'} Monitorías como monitor (estudiante 2): {len(mon_como_monitor)}")
    assert len(mon_como_monitor) == 1, "Estudiante 2 debería ser monitor de 1 monitoría"
    
    print("\n")
    
    # ===== RESUMEN =====
    print("="*60)
    print("  ✅ TODAS LAS PRUEBAS PASARON EXITOSAMENTE")
    print("="*60)
    print("\nResumen de pruebas:")
    print(f"  • {len(user_repo.get_all())} usuarios creados")
    print(f"  • {len(materia_repo.get_all())} materias disponibles")
    print(f"  • {len(monitoria_repo.get_all_activas())} monitorías activas")
    print(f"  • {len(postulacion_repo.get_by_estudiante(estudiante1.id)) + len(postulacion_repo.get_by_estudiante(estudiante2.id))} postulaciones realizadas")
    print(f"  • {len(asistencia_repo.get_by_monitoria(monitoria1.id))} asistencias registradas")
    print()
    
    # Limpiar base de datos de prueba
    test_db.close()
    if os.path.exists("test_monitorias.db"):
        os.remove("test_monitorias.db")
        print("✓ Base de datos de prueba eliminada\n")


# ==================== MAIN ====================

def main():
    """Función principal"""
    import sys
    
    # Verificar si se ejecutan las pruebas
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        try:
            ejecutar_pruebas_completas()
            return 0
        except AssertionError as e:
            print(f"\n❌ ERROR EN PRUEBAS: {e}\n")
            return 1
        except Exception as e:
            print(f"\n❌ ERROR INESPERADO: {e}\n")
            import traceback
            traceback.print_exc()
            return 1
    
    # Ejecutar interfaz normal
    try:
        app = ConsolaUI()
        app.mostrar_menu_principal()
        return 0
    except KeyboardInterrupt:
        print("\n\n¡Hasta luego! 👋\n")
        return 0
    except Exception as e:
        print(f"\n❌ ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())