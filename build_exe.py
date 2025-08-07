# build_exe.py
import PyInstaller.__main__
import sys
import os

def create_exe():
    # Define the name of your script
    script_name = "MedSekhmet_main.py"
    
    # Define PyInstaller arguments
    args = [
        script_name,  # Your main script
        '--onefile',  # Create a single executable file
        '--windowed',  # Don't show console window when running the executable
        '--name=ImageAnalyzer',  # Name of the executable
        # Add necessary hidden imports
        '--hidden-import=numpy',
        '--hidden-import=PIL',
        '--hidden-import=pydicom',
        '--hidden-import=matplotlib',
        # Explicitly exclude conflicting Qt bindings
        '--exclude-module=PySide6',
        '--exclude-module=PySide2',
        '--exclude-module=PyQt6',
        # Keep only PyQt5
        '--hidden-import=PyQt5',
        # Add data files that matplotlib needs
        '--add-data=' + os.path.join(sys.prefix, 'Lib/site-packages/matplotlib/mpl-data') + ';matplotlib/mpl-data',
    ]
    
    # Run PyInstaller
    PyInstaller.__main__.run(args)

if __name__ == "__main__":
    create_exe()