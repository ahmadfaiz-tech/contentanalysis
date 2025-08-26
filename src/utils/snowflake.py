"""
Snowflake ID Generator for Content Analysis System

Generates time-ordered, globally unique 64-bit IDs perfect for distributed systems.
Allows same file to be analyzed multiple times with unique IDs.

Structure (64-bit):
- 1 bit: Always 0 (positive number)
- 41 bits: Timestamp (milliseconds since epoch)
- 10 bits: Machine/Process ID (0-1023)
- 12 bits: Sequence number (0-4095)

Author: Content Analysis Team
Date: 2025
"""

import time
import threading
from typing import Optional


class SnowflakeIDGenerator:
    """
    Thread-safe Snowflake ID generator for unique content analysis IDs
    
    Allows infinite re-analysis of same files with guaranteed unique IDs
    """
    
    # Bit allocation
    TIMESTAMP_BITS = 41
    MACHINE_ID_BITS = 10
    SEQUENCE_BITS = 12
    
    # Maximum values
    MAX_MACHINE_ID = (1 << MACHINE_ID_BITS) - 1  # 1023
    MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1      # 4095
    
    # Bit shifts
    TIMESTAMP_SHIFT = MACHINE_ID_BITS + SEQUENCE_BITS  # 22
    MACHINE_ID_SHIFT = SEQUENCE_BITS                   # 12
    
    # Custom epoch: January 1, 2024 00:00:00 UTC (in milliseconds)
    DEFAULT_EPOCH = 1704067200000
    
    def __init__(self, machine_id: int = 1, datacenter_id: int = 1, 
                 epoch: Optional[int] = None):
        """
        Initialize Snowflake ID generator
        
        Args:
            machine_id: Unique machine/process identifier (0-31)
            datacenter_id: Datacenter identifier (0-31) 
            epoch: Custom epoch timestamp in milliseconds
        """
        # Combine datacenter and machine ID for 10-bit identifier
        self.machine_id = ((datacenter_id & 0x1F) << 5) | (machine_id & 0x1F)
        
        if self.machine_id > self.MAX_MACHINE_ID:
            raise ValueError(f"Machine ID must be between 0 and {self.MAX_MACHINE_ID}")
        
        self.epoch = epoch if epoch is not None else self.DEFAULT_EPOCH
        self.sequence = 0
        self.last_timestamp = -1
        self._lock = threading.Lock()
    
    def generate(self) -> int:
        """
        Generate a new unique Snowflake ID
        
        Returns:
            64-bit unique ID
            
        Raises:
            Exception: If system clock moves backwards
        """
        with self._lock:
            timestamp = self._current_timestamp()
            
            # Clock moved backwards - this should not happen in production
            if timestamp < self.last_timestamp:
                raise Exception(
                    f"Clock moved backwards! Refusing to generate ID. "
                    f"Last: {self.last_timestamp}, Current: {timestamp}"
                )
            
            # Same millisecond - increment sequence
            if timestamp == self.last_timestamp:
                self.sequence = (self.sequence + 1) & self.MAX_SEQUENCE
                
                # Sequence overflow - wait for next millisecond
                if self.sequence == 0:
                    timestamp = self._wait_next_millis(self.last_timestamp)
            else:
                # New millisecond - reset sequence
                self.sequence = 0
            
            self.last_timestamp = timestamp
            
            # Build 64-bit ID
            snowflake_id = (
                ((timestamp - self.epoch) << self.TIMESTAMP_SHIFT) |
                (self.machine_id << self.MACHINE_ID_SHIFT) |
                self.sequence
            )
            
            return snowflake_id
    
    def generate_string(self) -> str:
        """
        Generate Snowflake ID as string
        
        Returns:
            String representation of 64-bit ID
        """
        return str(self.generate())
    
    def parse_id(self, snowflake_id: int) -> dict:
        """
        Parse Snowflake ID to extract components
        
        Args:
            snowflake_id: 64-bit Snowflake ID
            
        Returns:
            Dictionary with timestamp, machine_id, and sequence
        """
        # Extract components
        timestamp = ((snowflake_id >> self.TIMESTAMP_SHIFT) + self.epoch)
        machine_id = (snowflake_id >> self.MACHINE_ID_SHIFT) & self.MAX_MACHINE_ID
        sequence = snowflake_id & self.MAX_SEQUENCE
        
        return {
            'id': snowflake_id,
            'timestamp': timestamp,
            'timestamp_readable': time.strftime(
                '%Y-%m-%d %H:%M:%S', 
                time.localtime(timestamp / 1000)
            ),
            'machine_id': machine_id,
            'datacenter_id': machine_id >> 5,
            'worker_id': machine_id & 0x1F,
            'sequence': sequence
        }
    
    def _current_timestamp(self) -> int:
        """
        Get current timestamp in milliseconds
        
        Returns:
            Current time in milliseconds
        """
        return int(time.time() * 1000)
    
    def _wait_next_millis(self, last_timestamp: int) -> int:
        """
        Wait until next millisecond
        
        Args:
            last_timestamp: Last generated timestamp
            
        Returns:
            Next timestamp after last_timestamp
        """
        timestamp = self._current_timestamp()
        while timestamp <= last_timestamp:
            timestamp = self._current_timestamp()
        return timestamp


# Global instance for convenience
_generator = None


def get_snowflake_id() -> int:
    """
    Get a new Snowflake ID using global generator
    
    Returns:
        64-bit unique ID
    """
    global _generator
    if _generator is None:
        _generator = SnowflakeIDGenerator()
    return _generator.generate()


def init_generator(machine_id: int = 1, datacenter_id: int = 1, 
                  epoch: Optional[int] = None):
    """
    Initialize global Snowflake generator with custom settings
    
    Args:
        machine_id: Unique machine identifier
        datacenter_id: Datacenter identifier
        epoch: Custom epoch timestamp
    """
    global _generator
    _generator = SnowflakeIDGenerator(machine_id, datacenter_id, epoch)


if __name__ == "__main__":
    # Test Snowflake ID generation
    import sys
    sys.path.append('/mnt/d/Projects/contentanalysis')
    
    print("Testing Snowflake ID Generator untuk Content Analysis")
    print("=" * 60)
    
    generator = SnowflakeIDGenerator(machine_id=1, datacenter_id=1)
    
    # Generate sample IDs
    print("\n📊 Generating 10 unique IDs for same file re-analysis:")
    ids = []
    for i in range(10):
        snowflake_id = generator.generate()
        ids.append(snowflake_id)
        parsed = generator.parse_id(snowflake_id)
        print(f"\nAnalysis #{i+1}:")
        print(f"  ID: {snowflake_id}")
        print(f"  Timestamp: {parsed['timestamp_readable']}")
        print(f"  Machine ID: {parsed['machine_id']}")
        print(f"  Sequence: {parsed['sequence']}")
        
        # Small delay to show timestamp progression
        if i < 9:
            time.sleep(0.001)
    
    print("\n✅ All IDs are unique:")
    print(f"  Total IDs: {len(ids)}")
    print(f"  Unique IDs: {len(set(ids))}")
    print(f"  Duplicates: {len(ids) - len(set(ids))}")
    
    print("\n💡 Benefits for Content Analysis:")
    print("  • Same file boleh analyze berulang kali")
    print("  • Setiap analysis dapat unique ID")
    print("  • Track model improvements dengan timestamp")
    print("  • No more duplicate key constraint errors!")