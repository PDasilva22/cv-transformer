"""
Fixtures compartidos para todos los tests
"""
import os
import sys
import pytest

# Añadir el backend al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
