"""
Export functionality for reports (PDF, Excel)
"""
import pandas as pd
from datetime import datetime
from utils import get_db_connection
import logging

logger = logging.getLogger(__name__)


def export_to_excel(roll_number=None, date=None, month=None, output_path='attendance_report.xlsx'):
    """Export attendance data to Excel"""
    try:
        conn = get_db_connection()
        
        if roll_number:
            query = "SELECT * FROM attendance WHERE rno = %s ORDER BY date1 DESC"
            df = pd.read_sql(query, conn, params=(roll_number,))
            sheet_name = f"Roll_{roll_number}"
        elif date:
            query = "SELECT * FROM attendance WHERE date1 = %s ORDER BY rno"
            df = pd.read_sql(query, conn, params=(date,))
            sheet_name = f"Date_{date.replace('-', '_')}"
        elif month:
            query = "SELECT * FROM attendance WHERE m1 = %s ORDER BY date1 DESC, rno"
            df = pd.read_sql(query, conn, params=(month,))
            sheet_name = f"Month_{month}"
        else:
            query = "SELECT * FROM attendance ORDER BY date1 DESC, rno"
            df = pd.read_sql(query, conn)
            sheet_name = "All_Attendance"
        
        conn.close()
        
        # Create Excel writer
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Auto-adjust column widths
            worksheet = writer.sheets[sheet_name]
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).map(len).max(),
                    len(str(col))
                ) + 2
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 50)
        
        logger.info(f"Excel report exported to {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Error exporting to Excel: {str(e)}")
        raise


def export_to_csv(roll_number=None, date=None, month=None, output_path='attendance_report.csv'):
    """Export attendance data to CSV"""
    try:
        conn = get_db_connection()
        
        if roll_number:
            query = "SELECT * FROM attendance WHERE rno = %s ORDER BY date1 DESC"
            df = pd.read_sql(query, conn, params=(roll_number,))
        elif date:
            query = "SELECT * FROM attendance WHERE date1 = %s ORDER BY rno"
            df = pd.read_sql(query, conn, params=(date,))
        elif month:
            query = "SELECT * FROM attendance WHERE m1 = %s ORDER BY date1 DESC, rno"
            df = pd.read_sql(query, conn, params=(month,))
        else:
            query = "SELECT * FROM attendance ORDER BY date1 DESC, rno"
            df = pd.read_sql(query, conn)
        
        conn.close()
        
        df.to_csv(output_path, index=False)
        logger.info(f"CSV report exported to {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Error exporting to CSV: {str(e)}")
        raise


def generate_summary_stats(roll_number=None):
    """Generate summary statistics for attendance"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if roll_number:
            query = "SELECT * FROM attendance WHERE rno = %s"
            cursor.execute(query, (roll_number,))
        else:
            query = "SELECT * FROM attendance"
            cursor.execute(query)
        
        records = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if not records:
            return None
        
        df = pd.DataFrame(records, columns=[
            'id', 'rno', 'in_time', 'in_status', 'out_time', 
            'out_status', 'overall_time', 'date1', 'm1'
        ])
        
        stats = {
            'total_records': len(df),
            'unique_students': df['rno'].nunique() if roll_number is None else 1,
            'early_coming': len(df[df['in_status'] == 'Early Coming']),
            'late_coming': len(df[df['in_status'] == 'Late Coming']),
            'afternoon_come': len(df[df['in_status'] == 'Afternoon Come']),
            'perfect_out': len(df[df['out_status'] == 'Perfect Out']),
            'early_out': len(df[df['out_status'] == 'Early Out']),
            'unique_dates': df['date1'].nunique(),
            'months_covered': df['m1'].nunique()
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Error generating stats: {str(e)}")
        return None

