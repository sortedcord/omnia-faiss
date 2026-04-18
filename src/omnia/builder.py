#!/usr/bin/env python3
"""
CLI entry point for the Omnia Scenario Builder.
Run: python -m omnia.scenario_builder_cli or ./src/omnia/scenario_builder_cli.py
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from omnia.tools.scenario_builder import main

if __name__ == "__main__":
    main()
