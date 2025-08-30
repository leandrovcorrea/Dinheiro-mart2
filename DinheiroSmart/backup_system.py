"""
Sistema de backup automático para o Dinheiro Smart
"""
import os
import shutil
import sqlite3
import schedule
import time
import logging
from datetime import datetime, timedelta
import zipfile
import threading

logger = logging.getLogger(__name__)

class BackupManager:
    def __init__(self, db_path="dinheiro_smart.db", backup_dir="backups"):
        self.db_path = db_path
        self.backup_dir = backup_dir
        self.ensure_backup_dir()
        self.setup_schedule()
    
    def ensure_backup_dir(self):
        """Garante que o diretório de backup existe"""
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)
    
    def create_backup(self):
        """Cria backup do banco de dados"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"backup_{timestamp}.db"
            backup_path = os.path.join(self.backup_dir, backup_filename)
            
            # Copia o arquivo do banco
            shutil.copy2(self.db_path, backup_path)
            
            # Comprime o backup
            zip_path = backup_path.replace('.db', '.zip')
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                zipf.write(backup_path, backup_filename)
            
            # Remove o arquivo não comprimido
            os.remove(backup_path)
            
            logger.info(f"Backup criado: {zip_path}")
            
            # Limpa backups antigos
            self.cleanup_old_backups()
            
            return zip_path
            
        except Exception as e:
            logger.error(f"Erro ao criar backup: {e}")
            return None
    
    def cleanup_old_backups(self, days_to_keep=30):
        """Remove backups antigos"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            for filename in os.listdir(self.backup_dir):
                if filename.startswith("backup_") and filename.endswith(".zip"):
                    file_path = os.path.join(self.backup_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getctime(file_path))
                    
                    if file_time < cutoff_date:
                        os.remove(file_path)
                        logger.info(f"Backup antigo removido: {filename}")
                        
        except Exception as e:
            logger.error(f"Erro ao limpar backups antigos: {e}")
    
    def restore_backup(self, backup_path):
        """Restaura backup do banco de dados"""
        try:
            if backup_path.endswith('.zip'):
                # Extrai o backup
                with zipfile.ZipFile(backup_path, 'r') as zipf:
                    zipf.extractall(self.backup_dir)
                    extracted_file = zipf.namelist()[0]
                    extracted_path = os.path.join(self.backup_dir, extracted_file)
            else:
                extracted_path = backup_path
            
            # Faz backup do banco atual antes de restaurar
            current_backup = f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            shutil.copy2(self.db_path, os.path.join(self.backup_dir, current_backup))
            
            # Restaura o backup
            shutil.copy2(extracted_path, self.db_path)
            
            logger.info(f"Backup restaurado de: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao restaurar backup: {e}")
            return False
    
    def setup_schedule(self):
        """Configura agendamento de backups"""
        # Backup diário às 2:00 AM
        schedule.every().day.at("02:00").do(self.create_backup)
        
        # Backup a cada 6 horas durante horário comercial
        schedule.every(6).hours.do(self.create_backup)
    
    def start_scheduler(self):
        """Inicia o agendador de backups em thread separada"""
        def run_scheduler():
            while True:
                schedule.run_pending()
                time.sleep(60)  # Verifica a cada minuto
        
        scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        scheduler_thread.start()
        logger.info("Agendador de backups iniciado")
    
    def get_backup_list(self):
        """Lista todos os backups disponíveis"""
        backups = []
        try:
            for filename in os.listdir(self.backup_dir):
                if filename.startswith("backup_") and filename.endswith(".zip"):
                    file_path = os.path.join(self.backup_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getctime(file_path))
                    file_size = os.path.getsize(file_path)
                    
                    backups.append({
                        'filename': filename,
                        'path': file_path,
                        'created': file_time,
                        'size': file_size
                    })
            
            return sorted(backups, key=lambda x: x['created'], reverse=True)
            
        except Exception as e:
            logger.error(f"Erro ao listar backups: {e}")
            return []

# Instância global do gerenciador de backup
backup_manager = BackupManager()