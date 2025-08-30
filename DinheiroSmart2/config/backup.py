import os
import shutil
import gzip
import json
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
import logging
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

class BackupManager:
    def __init__(self):
        self.backup_dir = os.getenv('BACKUP_DIR', './backups')
        self.s3_bucket = os.getenv('S3_BACKUP_BUCKET')
        self.retention_days = int(os.getenv('BACKUP_RETENTION_DAYS', '30'))
        
        # Create backup directory
        os.makedirs(self.backup_dir, exist_ok=True)
        
        # Initialize S3 client if configured
        if self.s3_bucket:
            try:
                self.s3_client = boto3.client('s3')
                logger.info("S3 backup configured")
            except Exception as e:
                logger.error(f"S3 backup setup failed: {e}")
                self.s3_client = None
        else:
            self.s3_client = None
    
    def backup_database(self) -> str:
        """Create database backup"""
        try:
            from config.database import engine
            import subprocess
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(self.backup_dir, f'db_backup_{timestamp}.sql')
            
            # Get database URL components
            db_url = str(engine.url)
            
            # Use pg_dump for PostgreSQL
            if 'postgresql' in db_url:
                cmd = [
                    'pg_dump',
                    '--no-password',
                    '--format=custom',
                    '--file', backup_file,
                    db_url
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode != 0:
                    raise Exception(f"pg_dump failed: {result.stderr}")
            
            # Compress backup
            compressed_file = f"{backup_file}.gz"
            with open(backup_file, 'rb') as f_in:
                with gzip.open(compressed_file, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove uncompressed file
            os.remove(backup_file)
            
            logger.info(f"Database backup created: {compressed_file}")
            return compressed_file
            
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            raise
    
    def backup_files(self) -> str:
        """Create files backup"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(self.backup_dir, f'files_backup_{timestamp}.tar.gz')
            
            # Files to backup
            files_to_backup = [
                'logs/',
                'config/',
                '.streamlit/',
                'data/'  # If you have data files
            ]
            
            import tarfile
            with tarfile.open(backup_file, 'w:gz') as tar:
                for file_path in files_to_backup:
                    if os.path.exists(file_path):
                        tar.add(file_path, arcname=file_path)
            
            logger.info(f"Files backup created: {backup_file}")
            return backup_file
            
        except Exception as e:
            logger.error(f"Files backup failed: {e}")
            raise
    
    def upload_to_s3(self, file_path: str) -> bool:
        """Upload backup to S3"""
        if not self.s3_client or not self.s3_bucket:
            return False
        
        try:
            file_name = os.path.basename(file_path)
            s3_key = f"backups/{datetime.now().strftime('%Y/%m')}/{file_name}"
            
            self.s3_client.upload_file(file_path, self.s3_bucket, s3_key)
            logger.info(f"Backup uploaded to S3: s3://{self.s3_bucket}/{s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"S3 upload failed: {e}")
            return False
    
    def cleanup_old_backups(self):
        """Remove old backup files"""
        try:
            cutoff_date = datetime.now() - timedelta(days=self.retention_days)
            
            for filename in os.listdir(self.backup_dir):
                file_path = os.path.join(self.backup_dir, filename)
                if os.path.isfile(file_path):
                    file_time = datetime.fromtimestamp(os.path.getctime(file_path))
                    if file_time < cutoff_date:
                        os.remove(file_path)
                        logger.info(f"Removed old backup: {filename}")
            
            # Cleanup S3 backups if configured
            if self.s3_client and self.s3_bucket:
                self._cleanup_s3_backups(cutoff_date)
                
        except Exception as e:
            logger.error(f"Backup cleanup failed: {e}")
    
    def _cleanup_s3_backups(self, cutoff_date: datetime):
        """Cleanup old S3 backups"""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.s3_bucket,
                Prefix='backups/'
            )
            
            for obj in response.get('Contents', []):
                if obj['LastModified'].replace(tzinfo=None) < cutoff_date:
                    self.s3_client.delete_object(
                        Bucket=self.s3_bucket,
                        Key=obj['Key']
                    )
                    logger.info(f"Removed old S3 backup: {obj['Key']}")
                    
        except Exception as e:
            logger.error(f"S3 cleanup failed: {e}")
    
    def create_full_backup(self):
        """Create complete backup (database + files)"""
        try:
            logger.info("Starting full backup...")
            
            # Create database backup
            db_backup = self.backup_database()
            
            # Create files backup
            files_backup = self.backup_files()
            
            # Upload to S3 if configured
            if self.s3_client:
                self.upload_to_s3(db_backup)
                self.upload_to_s3(files_backup)
            
            # Cleanup old backups
            self.cleanup_old_backups()
            
            logger.info("Full backup completed successfully")
            
        except Exception as e:
            logger.error(f"Full backup failed: {e}")
            raise

# Backup scheduler
class BackupScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.backup_manager = BackupManager()
    
    def start(self):
        """Start backup scheduler"""
        # Daily full backup at 2 AM
        self.scheduler.add_job(
            func=self.backup_manager.create_full_backup,
            trigger="cron",
            hour=2,
            minute=0,
            id='daily_backup'
        )
        
        # Weekly cleanup
        self.scheduler.add_job(
            func=self.backup_manager.cleanup_old_backups,
            trigger="cron",
            day_of_week=0,  # Sunday
            hour=3,
            minute=0,
            id='weekly_cleanup'
        )
        
        self.scheduler.start()
        logger.info("Backup scheduler started")
    
    def stop(self):
        """Stop backup scheduler"""
        self.scheduler.shutdown()
        logger.info("Backup scheduler stopped")

# Global instances
backup_manager = BackupManager()
backup_scheduler = BackupScheduler()

# Auto-start scheduler if enabled
if os.getenv('ENABLE_BACKUPS', 'true').lower() == 'true':
    backup_scheduler.start()