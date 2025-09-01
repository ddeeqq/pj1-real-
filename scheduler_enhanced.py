"""
Automated Data Collection Scheduler (Integrated Version)
"""
import schedule
import time
import logging
import psutil
import json
from datetime import datetime, timedelta
import sys
import os
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from crawlers.integrated_crawler_system import IntegratedCrawlerSystem
from config.config import POPULAR_MODELS

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/scheduler_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EnhancedDataScheduler:
    def __init__(self, config_path='config/scheduler_config.json'):
        self.config = self._load_config(config_path)
        self.stats = {
            'total_runs': 0,
            'successful_runs': 0,
            'failed_runs': 0,
            'last_run': None,
            'performance_metrics': []
        }

        # Create an instance of the integrated crawler system
        self.integrated_crawler = IntegratedCrawlerSystem(config=self.config.get('crawling', {}))
        logger.info("✅ Integrated crawler system initialized.")
        
    def _load_config(self, config_path):
        """Load configuration file"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                logger.info(f" Configuration file loaded: {config_path}")
                return config
        except FileNotFoundError:
            logger.error(f"[ERROR] Configuration file not found: {config_path}")
            sys.exit(1)
        except json.JSONDecodeError:
            logger.error(f"[ERROR] The configuration file is not in a valid JSON format: {config_path}")
            sys.exit(1)
        except Exception as e:
            logger.error(f"[ERROR] Error loading configuration file: {e}")
            sys.exit(1)

    def check_system_resources(self):
        """Check system resources"""
        try:
            limits = self.config.get('resource_limits', {})
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            resources = {
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available': memory.available // (1024**3),  # GB
                'disk_percent': disk.percent,
                'disk_free': disk.free // (1024**3)  # GB
            }
            
            logger.info(f"[SYSTEM] System resources: CPU {cpu_percent}%, RAM {memory.percent}%, Disk {disk.percent}%")
            
            if cpu_percent > limits.get('max_cpu_percent', 80):
                logger.warning(f"High CPU usage: {cpu_percent}%")
            if memory.percent > limits.get('max_memory_percent', 85):
                logger.warning(f"High memory usage: {memory.percent}%")
            if disk.percent > limits.get('max_disk_percent', 90):
                logger.warning(f"High disk usage: {disk.percent}%")
                
            return resources
            
        except Exception as e:
            logger.error(f"Failed to check system resources: {e}")
            return None
    
    def send_email_notification(self, subject, message):
        """Send email notification"""
        email_conf = self.config.get('email', {})
        if not email_conf.get('enabled') or not email_conf.get('recipients'):
            return
            
        try:
            msg = MimeMultipart()
            msg['From'] = email_conf['email']
            msg['To'] = ', '.join(email_conf['recipients'])
            msg['Subject'] = f"[CarEncyclopedia] {subject}"
            
            msg.attach(MimeText(message, 'plain', 'utf-8'))
            
            server = smtplib.SMTP(email_conf['smtp_server'], email_conf['smtp_port'])
            server.starttls()
            server.login(email_conf['email'], email_conf['password'])
            text = msg.as_string()
            server.sendmail(email_conf['email'], email_conf['recipients'], text)
            server.quit()
            
            logger.info(" Email notification sent successfully")
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
    
    def retry_with_backoff(self, func, *args, **kwargs):
        """Retry logic with exponential backoff"""
        max_retries = self.config.get('scheduler', {}).get('max_retries', 3)
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                wait_time = 2 ** attempt
                logger.warning(f" Task failed (attempt {attempt + 1}/{max_retries}): {e}")
                
                if attempt < max_retries - 1:
                    logger.info(f" Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.error(f" Maximum number of retries exceeded. Task failed: {func.__name__}")
                    raise
    
    def validate_collected_data(self, source, records_collected):
        """Validate collected data quality"""
        alerts_conf = self.config.get('alerts', {})
        if not self.config.get('scheduler', {}).get('enable_data_validation', True):
            return

        try:
            from database.db_helper import db_helper
            
            query = "SELECT AVG(records_collected) as avg_records, COUNT(*) as log_count FROM CrawlingLog WHERE source = %s AND status = 'Completed' AND started_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)"
            result = db_helper.execute_query(query, [source])
            
            if result and result[0]['log_count'] > 0:
                avg_records = result[0]['avg_records'] or 0
                threshold = alerts_conf.get('data_collection_drop_threshold', 0.5)
                
                if records_collected < avg_records * threshold:
                    logger.warning(f"⚠️ Sharp drop in data collection: {source} (Average: {avg_records:.0f}, Current: {records_collected})")
                    self.send_email_notification(
                        f"Sharp Drop in Data Collection Alert",
                        f"Source: {source}\nAverage collection: {avg_records:.0f}\nCurrent collection: {records_collected}\n\nCheck required.")
                elif records_collected > avg_records * 2:
                    logger.info(f" Increase in data collection: {source} (Average: {avg_records:.0f}, Current: {records_collected})")
                    
        except Exception as e:
            logger.error(f"Data validation failed: {e}")
    
    def backup_database(self):
        """Database backup"""
        try:
            from database.db_helper import db_helper
            import pandas as pd
            
            backup_dir = f"data/backup/{datetime.now().strftime('%Y%m%d')}"
            os.makedirs(backup_dir, exist_ok=True)
            
            important_tables = ['CarModel', 'UsedCarPrice', 'RecallInfo', 'FAQ']
            
            for table in important_tables:
                try:
                    df = db_helper.fetch_dataframe(f"SELECT * FROM {table}")
                    if not df.empty:
                        backup_file = os.path.join(backup_dir, f"{table}_{datetime.now().strftime('%H%M')}.csv")
                        df.to_csv(backup_file, index=False, encoding='utf-8')
                        logger.info(f"📁 {table} backup complete ({len(df)} records)")
                except Exception as e:
                    logger.error(f"Table {table} backup failed: {e}")
            logger.info(f" Database backup complete: {backup_dir}")
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")

    def daily_used_car_update(self):
        """Daily used car market price update"""
        start_time = datetime.now()
        logger.info(" Daily used car market price update started...")
        
        resources = self.check_system_resources()
        
        try:
            car_list = [{'manufacturer': m, 'model_name': models[0]} for m, models in POPULAR_MODELS.items()]
            
            results = self.retry_with_backoff(lambda: self.integrated_crawler.crawl_used_cars(car_list))
            
            total_collected = sum(results.values())
            logger.info(f" Used car crawling complete: Total {total_collected} records collected")
            for source, count in results.items():
                self.validate_collected_data(source, count)

            duration = (datetime.now() - start_time).total_seconds()
            
            self.stats['successful_runs'] += 1
            if self.config.get('scheduler', {}).get('enable_performance_monitoring', True):
                self.stats['performance_metrics'].append({
                    'task': 'daily_used_car_update', 'duration': duration, 'records': total_collected,
                    'timestamp': start_time.isoformat(), 'resources': resources
                })
            
            logger.info(f" Daily market price update complete (Duration: {duration:.1f}s)")
            
        except Exception as e:
            self.stats['failed_runs'] += 1
            logger.error(f"[ERROR] Market price update failed: {e}")
            if self.config.get('email', {}).get('send_error_alerts', True):
                self.send_email_notification("Market Price Update Failed", f"Time: {start_time}\nError: {str(e)}\n\nCheck required.")
        finally:
            self.stats['total_runs'] += 1
            self.stats['last_run'] = datetime.now().isoformat()

    def weekly_recall_update(self):
        """Weekly recall information update"""
        start_time = datetime.now()
        logger.info(" Weekly recall information update started...")
        
        try:
            recall_collected = self.retry_with_backoff(self.integrated_crawler.crawl_recalls)
            logger.info(f" Recall information crawling complete: {recall_collected} records collected")
            
            from database.db_helper import db_helper
            keywords = self.config.get('alerts', {}).get('critical_recall_keywords', ['Fire', 'Brake'])
            placeholders = ','.join(['%s'] * len(keywords))
            query = f"SELECT COUNT(*) as count FROM RecallInfo WHERE ({' OR '.join(['recall_title LIKE %s'] * len(keywords))}) AND recall_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)"
            params = [f'%{keyword}%' for keyword in keywords]
            
            critical_recalls = db_helper.execute_query(query, params)
            
            if critical_recalls and critical_recalls[0]['count'] > 0:
                count = critical_recalls[0]['count']
                logger.warning(f" Attention: {count} serious recalls occurred in the last week")
                if self.config.get('alerts', {}).get('notify_on_new_critical_recalls', True):
                    self.send_email_notification(f"{count} serious recalls occurred", f"{count} high-severity recalls have occurred in the last week.\nPlease check the system.")
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f" Recall information update complete (Duration: {duration:.1f}s)")
            
        except Exception as e:
            logger.error(f"[ERROR] Recall update failed: {e}")

    def enhanced_health_check(self):
        """Enhanced system health check"""
        logger.info(" Comprehensive system health check...")
        health_status = {'database': False, 'disk_space': False, 'memory': False, 'recent_errors': 0, 'data_freshness': False}
        
        try:
            from database.db_helper import db_helper
            with db_helper.get_db_connection():
                health_status['database'] = True
            logger.info(" Database connection normal")
            
            resources = self.check_system_resources()
            if resources:
                limits = self.config.get('resource_limits', {})
                health_status['disk_space'] = resources['disk_percent'] < limits.get('max_disk_percent', 90)
                health_status['memory'] = resources['memory_percent'] < limits.get('max_memory_percent', 85)
            
            error_logs = db_helper.execute_query("SELECT COUNT(*) as error_count FROM CrawlingLog WHERE status = 'Failed' AND started_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)")
            if error_logs:
                health_status['recent_errors'] = error_logs[0]['error_count']
                if health_status['recent_errors'] > 0:
                    logger.warning(f"⚠️ Recent 24-hour errors: {health_status['recent_errors']} records")
            
            latest_data = db_helper.execute_query("SELECT MAX(collected_date) as latest_date FROM UsedCarPrice")
            if latest_data and latest_data[0]['latest_date']:
                days_old = (datetime.now().date() - latest_data[0]['latest_date']).days
                health_status['data_freshness'] = days_old <= 3
                if days_old > 7:
                    logger.warning(f"⚠️ Price data is {days_old} days old.")
            
            passed_checks = sum(v for k, v in health_status.items() if k != 'recent_errors' and v)
            total_checks = len(health_status) - 1
            health_score = (passed_checks / total_checks) * 100 if total_checks > 0 else 0
            logger.info(f"🏥 System health: {health_score:.0f}% ({passed_checks}/{total_checks})")
            
            if health_score < self.config.get('alerts', {}).get('system_health_threshold', 70):
                self.send_email_notification(f"System Health Degradation ({health_score:.0f}%)", f"Please check the system status.\n\nStatus information:\n{json.dumps(health_status, indent=2, ensure_ascii=False)}")
            
        except Exception as e:
            logger.error(f"[ERROR] Health check failed: {e}")

    def cleanup_old_data_enhanced(self):
        """Enhanced old data cleanup"""
        logger.info("🧹 Data cleanup started...")
        try:
            from database.db_helper import db_helper
            retention_conf = self.config.get('data_retention', {})
            
            price_days = retention_conf.get('price_data_days', 30)
            deleted_prices = db_helper.execute_query(f"DELETE FROM UsedCarPrice WHERE collected_date < DATE_SUB(CURDATE(), INTERVAL {price_days} DAY)", fetch=False)
            logger.info(f" {deleted_prices} price data records older than {price_days} days cleaned up")
            
            log_days = retention_conf.get('log_data_days', 90)
            deleted_logs = db_helper.execute_query(f"DELETE FROM CrawlingLog WHERE started_at < DATE_SUB(NOW(), INTERVAL {log_days} DAY)", fetch=False)
            logger.info(f" {deleted_logs} log records older than {log_days} days cleaned up")
            
        except Exception as e:
            logger.error(f"[ERROR] Data cleanup failed: {e}")

    def generate_daily_report(self):
        """Generate daily report"""
        if not self.config.get('email', {}).get('send_daily_reports', True):
            return
        logger.info("📄 Generating daily report...")
        # Report generation logic
        
    def setup_schedule(self):
        """Set up schedule"""
        schedule.every().day.at("03:00").do(self.daily_used_car_update)
        if self.config.get('email', {}).get('send_daily_reports', True):
            schedule.every().day.at("23:30").do(self.generate_daily_report)
        
        schedule.every().monday.at("04:00").do(self.weekly_recall_update)
        schedule.every().sunday.at("02:00").do(self.cleanup_old_data_enhanced)
        schedule.every().sunday.at("01:00").do(self.backup_database)
        
        schedule.every().hour.do(self.enhanced_health_check)
        
        logger.info(" Schedule setup complete")
    
    def run(self):
        """Run scheduler"""
        logger.info("🚀 Starting data collection scheduler...")
        self.enhanced_health_check()
        self.setup_schedule()
        
        logger.info(" Scheduler is running. Press Ctrl+C to exit.")
        try:
            while True:
                schedule.run_pending()
                delay = self.config.get('scheduler', {}).get('delay_between_tasks', 60)
                time.sleep(delay)
        except KeyboardInterrupt:
            logger.info("🛑 Stopping scheduler...")
            logger.info(" Scheduler stopped gracefully.")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Data Collection Scheduler')
    parser.add_argument('--config', default='config/scheduler_config.json', help='Configuration file path (JSON)')
    parser.add_argument('--task', choices=['price', 'recall', 'health', 'cleanup', 'report', 'backup'], help='Run a specific task only')
    
    args = parser.parse_args()
    
    scheduler = EnhancedDataScheduler(config_path=args.config)
    
    if args.task:
        logger.info(f" Running a single task: {args.task}")
        tasks = {
            'price': scheduler.daily_used_car_update,
            'recall': scheduler.weekly_recall_update,
            'health': scheduler.enhanced_health_check,
            'cleanup': scheduler.cleanup_old_data_enhanced,
            'report': scheduler.generate_daily_report,
            'backup': scheduler.backup_database,
        }
        task_func = tasks.get(args.task)
        if task_func:
            task_func()
        else:
            logger.error(f"Unknown task: {args.task}")
    else:
        scheduler.run()