import numpy as np
import pydicom
from PIL import Image
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Rectangle
import json
import os

class ImageAnalyzer:
    def __init__(self, root):
        self.root = root
        self.root.title("Image SNR/CNR Analyzer")
        
        # Initialize variables
        self.image_data = None
        self.selected_regions = []
        self.current_rectangle = None
        self.selecting = False
        self.rect_start = None
        
        # Persistent regions file
        self.regions_file = 'saved_regions.json'
        
        # Create GUI elements
        self.setup_gui()
        
    def setup_gui(self):
        # Frame for buttons
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)
        
        # Create buttons
        self.load_image_button = tk.Button(button_frame, text="Load Image (JPEG/PNG)", command=self.load_standard_image)
        self.load_image_button.pack(side=tk.LEFT, padx=5)
        
        self.load_dicom_button = tk.Button(button_frame, text="Load DICOM", command=self.load_dicom_image)
        self.load_dicom_button.pack(side=tk.LEFT, padx=5)
        
        self.manual_region_button = tk.Button(button_frame, text="Add Manual Region", command=self.add_manual_region)
        self.manual_region_button.pack(side=tk.LEFT, padx=5)
        
        self.clear_button = tk.Button(button_frame, text="Clear Regions", command=self.clear_regions)
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        self.calculate_button = tk.Button(button_frame, text="Calculate SNR/CNR", command=self.calculate_metrics)
        self.calculate_button.pack(side=tk.LEFT, padx=5)
        
        # Create matplotlib figure
        self.fig, self.ax = plt.subplots(figsize=(8, 8))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Bind mouse events
        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_motion)
        
    def is_dicom_file(self, file_path):
        try:
            with open(file_path, 'rb') as f:
                header = f.read(132)
                return b'DICM' in header
        except Exception:
            return False
    
    def save_regions(self, image_shape):
        # Save regions with corresponding image shape
        regions_data = {
            'shape': list(image_shape),
            'regions': self.selected_regions
        }
        
        with open(self.regions_file, 'w') as f:
            json.dump(regions_data, f)
    
    def load_saved_regions(self, current_shape):
        if not os.path.exists(self.regions_file):
            return []
        
        with open(self.regions_file, 'r') as f:
            saved_data = json.load(f)
        
        # Check if saved image shape matches current image shape
        if saved_data['shape'] == list(current_shape):
            return saved_data['regions']
        
        return []
    
    def load_standard_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png")])
        
        if not file_path:
            return
            
        try:
            # Convert to grayscale
            img = np.array(Image.open(file_path).convert('L'))
            self.image_data = img
            
            # Try to load saved regions
            self.selected_regions = self.load_saved_regions(img.shape)
            
            self.display_image()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image: {str(e)}")
    
    def load_dicom_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("All Files", "*.*")])
        
        if not file_path:
            return
            
        try:
            # Check if it's a DICOM file
            if not self.is_dicom_file(file_path):
                messagebox.showerror("Error", "Selected file is not a valid DICOM file")
                return
            
            # Read DICOM file
            ds = pydicom.dcmread(file_path)
            self.image_data = ds.pixel_array
            
            # Try to load saved regions
            self.selected_regions = self.load_saved_regions(self.image_data.shape)
            
            self.display_image()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load DICOM image: {str(e)}")
    
    def add_manual_region(self):
        if self.image_data is None:
            messagebox.showwarning("Warning", "Load an image first")
            return
        
        # Prompt for coordinates
        x = simpledialog.askinteger("Input", "Enter X coordinate:", parent=self.root, minvalue=0, maxvalue=self.image_data.shape[1])
        if x is None:
            return
        
        y = simpledialog.askinteger("Input", "Enter Y coordinate:", parent=self.root, minvalue=0, maxvalue=self.image_data.shape[0])
        if y is None:
            return
        
        width = simpledialog.askinteger("Input", "Enter Width:", parent=self.root, minvalue=1, maxvalue=self.image_data.shape[1]-x)
        if width is None:
            return
        
        height = simpledialog.askinteger("Input", "Enter Height:", parent=self.root, minvalue=1, maxvalue=self.image_data.shape[0]-y)
        if height is None:
            return
        
        # Create region
        new_region = {
            'x': x,
            'y': y,
            'width': width,
            'height': height
        }
        
        self.selected_regions.append(new_region)
        
        # Save regions with current image shape
        self.save_regions(self.image_data.shape)
        
        # Redisplay to show new region
        self.display_image()
            
    def display_image(self):
        self.ax.clear()
        self.ax.imshow(self.image_data, cmap='gray')
        
        # Redraw saved regions
        for region in self.selected_regions:
            rect = Rectangle(
                (region['x'], region['y']), 
                region['width'], region['height'],
                fill=False, edgecolor='red'
            )
            self.ax.add_patch(rect)
        
        self.canvas.draw()
        
    def on_press(self, event):
        if event.inaxes != self.ax:
            return
            
        self.selecting = True
        self.rect_start = (event.xdata, event.ydata)
        
    def on_motion(self, event):
        if not self.selecting or event.inaxes != self.ax:
            return
            
        if self.current_rectangle:
            self.current_rectangle.remove()
            
        width = event.xdata - self.rect_start[0]
        height = event.ydata - self.rect_start[1]
        
        self.current_rectangle = Rectangle(
            self.rect_start, width, height,
            fill=False, edgecolor='red')
        self.ax.add_patch(self.current_rectangle)
        self.canvas.draw()
        
    def on_release(self, event):
        if not self.selecting or event.inaxes != self.ax:
            return
            
        self.selecting = False
        if self.current_rectangle:
            new_region = {
                'x': int(min(self.rect_start[0], event.xdata)),
                'y': int(min(self.rect_start[1], event.ydata)),
                'width': int(abs(event.xdata - self.rect_start[0])),
                'height': int(abs(event.ydata - self.rect_start[1]))
            }
            self.selected_regions.append(new_region)
            self.current_rectangle = None
            
            # Save regions with current image shape
            self.save_regions(self.image_data.shape)
            
            # Redisplay to show new region
            self.display_image()
            
    def clear_regions(self):
        self.selected_regions = []
        
        # Remove saved regions file
        if os.path.exists(self.regions_file):
            os.remove(self.regions_file)
        
        self.display_image()
        
    def calculate_metrics(self):
        if len(self.selected_regions) < 2:
            messagebox.showwarning("Warning", "Please select at least two regions")
            return
            
        # Calculate metrics for the first two regions
        region1 = self.selected_regions[0]
        region2 = self.selected_regions[1]
        
        # Extract region data
        roi1 = self.image_data[
            region1['y']:region1['y']+region1['height'],
            region1['x']:region1['x']+region1['width']
        ]
        roi2 = self.image_data[
            region2['y']:region2['y']+region2['height'],
            region2['x']:region2['x']+region2['width']
        ]
        
        # Calculate metrics
        signal1 = np.mean(roi1)
        noise1 = np.std(roi1)
        signal2 = np.mean(roi2)
        noise2 = np.std(roi2)
        
        snr1 = signal1 / noise1 if noise1 != 0 else 0
        snr2 = signal2 / noise2 if noise2 != 0 else 0
        
        # Calculate CNR
        cnr = abs(signal1 - signal2) / np.sqrt((noise1**2 + noise2**2)/2)
        
        # Display results
        messagebox.showinfo("Results",
            f"Region 1 SNR: {snr1:.2f}\n"
            f"Region 2 SNR: {snr2:.2f}\n"
            f"CNR between regions: {cnr:.2f}")

def main():
    root = tk.Tk()
    app = ImageAnalyzer(root)
    root.mainloop()

if __name__ == "__main__":
    main()