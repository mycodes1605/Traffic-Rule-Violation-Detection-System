"""
Database module for Traffic Violation Detection System
Handles SQLite database operations for storing violation records
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

class ViolationDatabase:
    def __init__(self, db_path: str = "violations.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create violations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                violation_type TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                location TEXT,
                image_path TEXT,
                confidence REAL,
                vehicle_id TEXT,
                additional_data TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create violation types table for reference
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS violation_types (
                id INTEGER PRIMARY KEY,
                type_name TEXT UNIQUE NOT NULL,
                description TEXT,
                severity_level INTEGER DEFAULT 1
            )
        ''')
        
        # Insert default violation types
        violation_types = [
            ('red_light_jump', 'Vehicle crossed stop line on red light', 3),
            ('helmet_violation', 'Person on two-wheeler without helmet', 2),
            ('lane_violation', 'Vehicle crossed prohibited lane markings', 2),
            ('overspeed', 'Vehicle exceeded speed limit', 3),
            ('illegal_parking', 'Vehicle parked in no-parking zone', 1),
            ('mobile_phone_use', 'Person using mobile phone while driving', 2),
            ('triple_riding', 'Three or more persons on two-wheeler', 2)
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO violation_types (type_name, description, severity_level)
            VALUES (?, ?, ?)
        ''', violation_types)
        
        conn.commit()
        conn.close()
    
    def add_violation(self, violation_type: str, location: str = None, 
                     image_path: str = None, confidence: float = None,
                     vehicle_id: str = None, additional_data: Dict = None) -> int:
        """Add a new violation record to the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        additional_data_json = json.dumps(additional_data) if additional_data else None
        
        cursor.execute('''
            INSERT INTO violations 
            (violation_type, timestamp, location, image_path, confidence, vehicle_id, additional_data)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (violation_type, datetime.now(), location, image_path, 
              confidence, vehicle_id, additional_data_json))
        
        violation_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return violation_id
    
    def get_violations(self, limit: int = 100, offset: int = 0, 
                      violation_type: str = None) -> List[Dict]:
        """Retrieve violations from the database"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT * FROM violations"
        params = []
        
        if violation_type:
            query += " WHERE violation_type = ?"
            params.append(violation_type)
        
        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        violations = []
        for row in rows:
            violation = dict(row)
            if violation['additional_data']:
                violation['additional_data'] = json.loads(violation['additional_data'])
            violations.append(violation)
        
        conn.close()
        return violations
    
    def get_violation_by_id(self, violation_id: int) -> Optional[Dict]:
        """Get a specific violation by ID"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM violations WHERE id = ?", (violation_id,))
        row = cursor.fetchone()
        
        if row:
            violation = dict(row)
            if violation['additional_data']:
                violation['additional_data'] = json.loads(violation['additional_data'])
            conn.close()
            return violation
        
        conn.close()
        return None
    
    def get_violation_stats(self) -> Dict:
        """Get violation statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Total violations
        cursor.execute("SELECT COUNT(*) FROM violations")
        total_violations = cursor.fetchone()[0]
        
        # Violations by type
        cursor.execute('''
            SELECT violation_type, COUNT(*) as count 
            FROM violations 
            GROUP BY violation_type 
            ORDER BY count DESC
        ''')
        violations_by_type = dict(cursor.fetchall())
        
        # Recent violations (last 24 hours)
        cursor.execute('''
            SELECT COUNT(*) FROM violations 
            WHERE timestamp > datetime('now', '-1 day')
        ''')
        recent_violations = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_violations': total_violations,
            'violations_by_type': violations_by_type,
            'recent_violations_24h': recent_violations
        }
    
    def delete_violations_by_type(self, violation_types: List[str]) -> int:
        """Delete violations by specific types"""
        if not violation_types:
            return 0
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get violation IDs to delete for image cleanup
        placeholders = ','.join(['?' for _ in violation_types])
        cursor.execute(f"""
            SELECT id FROM violations 
            WHERE violation_type IN ({placeholders})
        """, violation_types)
        violation_ids = [row[0] for row in cursor.fetchall()]
        
        # Delete violations
        cursor.execute(f"""
            DELETE FROM violations 
            WHERE violation_type IN ({placeholders})
        """, violation_types)
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        # Clean up associated images
        for violation_id in violation_ids:
            image_path = f"violation_images/violation_{violation_id}.jpg"
            if os.path.exists(image_path):
                try:
                    os.remove(image_path)
                except OSError:
                    pass  # Ignore if file doesn't exist
        
        return deleted_count
    
    def delete_violations_by_date_range(self, start_date: str, end_date: str) -> int:
        """Delete violations within a date range"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get violation IDs to delete for image cleanup
        cursor.execute("""
            SELECT id FROM violations 
            WHERE timestamp BETWEEN ? AND ?
        """, (start_date, end_date))
        violation_ids = [row[0] for row in cursor.fetchall()]
        
        # Delete violations
        cursor.execute("""
            DELETE FROM violations 
            WHERE timestamp BETWEEN ? AND ?
        """, (start_date, end_date))
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        # Clean up associated images
        for violation_id in violation_ids:
            image_path = f"violation_images/violation_{violation_id}.jpg"
            if os.path.exists(image_path):
                try:
                    os.remove(image_path)
                except OSError:
                    pass  # Ignore if file doesn't exist
        
        return deleted_count
    
    def delete_violation_by_id(self, violation_id: int) -> bool:
        """Delete a specific violation by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if violation exists
        cursor.execute("SELECT id FROM violations WHERE id = ?", (violation_id,))
        if not cursor.fetchone():
            conn.close()
            return False
        
        # Delete violation
        cursor.execute("DELETE FROM violations WHERE id = ?", (violation_id,))
        conn.commit()
        conn.close()
        
        # Clean up associated image
        image_path = f"violation_images/violation_{violation_id}.jpg"
        if os.path.exists(image_path):
            try:
                os.remove(image_path)
            except OSError:
                pass  # Ignore if file doesn't exist
        
        return True
    
    def delete_all_violations(self) -> int:
        """Delete all violations and associated data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get all violation IDs for image cleanup
        cursor.execute("SELECT id FROM violations")
        violation_ids = [row[0] for row in cursor.fetchall()]
        
        # Delete all violations
        cursor.execute("DELETE FROM violations")
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        # Clean up all associated images
        for violation_id in violation_ids:
            image_path = f"violation_images/violation_{violation_id}.jpg"
            if os.path.exists(image_path):
                try:
                    os.remove(image_path)
                except OSError:
                    pass  # Ignore if file doesn't exist
        
        return deleted_count
    
    def get_violation_types(self) -> List[str]:
        """Get all unique violation types in the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT violation_type FROM violations ORDER BY violation_type")
        types = [row[0] for row in cursor.fetchall()]
        conn.close()
        return types
    
    def get_violations_by_type(self, violation_type: str, limit: int = 100) -> List[Dict]:
        """Get violations by specific type"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, violation_type, timestamp, location, confidence, additional_data
            FROM violations 
            WHERE violation_type = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (violation_type, limit))
        
        violations = []
        for row in cursor.fetchall():
            violations.append({
                'id': row[0],
                'violation_type': row[1],
                'timestamp': row[2],
                'location': row[3],
                'confidence': row[4],
                'additional_data': json.loads(row[5]) if row[5] else {}
            })
        
        conn.close()
        return violations
