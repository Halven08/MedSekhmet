import os
import json
import numpy as np
import pydicom
from PIL import Image
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

# Try to import ttkthemes for Material-like appearance
try:
    from ttkthemes import ThemedTk
    HAS_THEMES = True
except ImportError:
    HAS_THEMES = False
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Rectangle


class MedSekhmet:
    """
    GUI application for analyzing SNR and CNR in medical images (JPEG/PNG/DICOM).
    Allows users to load images, select regions of interest, and compute SNR/CNR metrics.
    """

    def __init__(self, root: tk.Tk) -> None:
        """
        Initialize the MedSekhmet application.
        """
        self.root = root
        if HAS_THEMES and isinstance(self.root, tk.Tk):
            # Re-initialize root as ThemedTk for Material look
            self.root.destroy()
            self.root = ThemedTk(theme="arc")  # 'arc' is Material-like
        self.root.title("MedSekhmet SNR/CNR Analyzer")
        self._setup_material_style()


        # Initialize variables
        self.image_data: np.ndarray | None = None
        self.selected_regions: list[dict[str, int]] = []
        self.current_rectangle: Rectangle | None = None
        self.selecting: bool = False
        self.rect_start: tuple[float, float] | None = None

        # Persistent regions file
        self.regions_file: str = 'saved_regions.json'

        # Create GUI elements
        self._setup_gui()

    def _setup_material_style(self):
        """Apply Material-inspired style to ttk widgets."""
        style = ttk.Style(self.root)
        if HAS_THEMES:
            # Theme already set by ThemedTk
            pass
        else:
            # Fallback: set colors manually
            style.theme_use("clam")
        # Material-inspired colors
        primary = "#1976D2"
        accent = "#FFC107"
        bg = "#FAFAFA"
        fg = "#212121"
        style.configure("TButton",
                        font=("Segoe UI", 11, "bold"),
                        padding=8,
                        background=primary,
                        foreground="white",
                        borderwidth=0)
        style.map("TButton",
                  background=[("active", "#1565C0"), ("pressed", "#0D47A1")])
        style.configure("TLabel",
                        font=("Segoe UI", 11),
                        background=bg,
                        foreground=fg)
        style.configure("TFrame", background=bg)
        self.root.configure(bg=bg)

    def _setup_gui(self) -> None:
        """Set up the GUI components and event bindings."""
        button_frame = ttk.Frame(self.root, style="TFrame")
        button_frame.pack(pady=10, padx=10, fill=tk.X)

        self.load_image_button = ttk.Button(
            button_frame, text="Load Image (JPEG/PNG)", command=self.load_standard_image, style="TButton"
        )
        self.load_image_button.pack(side=tk.LEFT, padx=8, ipadx=4, ipady=2)

        self.load_dicom_button = ttk.Button(
            button_frame, text="Load DICOM", command=self.load_dicom_image, style="TButton"
        )
        self.load_dicom_button.pack(side=tk.LEFT, padx=8, ipadx=4, ipady=2)

        self.manual_region_button = ttk.Button(
            button_frame, text="Add Manual Region", command=self.add_manual_region, style="TButton"
        )
        self.manual_region_button.pack(side=tk.LEFT, padx=8, ipadx=4, ipady=2)

        self.clear_button = ttk.Button(
            button_frame, text="Clear Regions", command=self.clear_regions, style="TButton"
        )
        self.clear_button.pack(side=tk.LEFT, padx=8, ipadx=4, ipady=2)

        self.copy_button = ttk.Button(
            button_frame, text="Copy to clipboard!", command=self.copy_metrics_to_clipboard, style="TButton"
        )
        self.copy_button.pack(side=tk.LEFT, padx=8, ipadx=4, ipady=2)

        self.fig, self.ax = plt.subplots(figsize=(8, 8))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.metrics_label = ttk.Label(self.root, text="", style="TLabel", anchor="w", justify=tk.LEFT)
        self.metrics_label.pack(fill=tk.X, padx=16, pady=10)

        self.canvas.mpl_connect('button_press_event', self._on_press)
        self.canvas.mpl_connect('button_release_event', self._on_release)
        self.canvas.mpl_connect('motion_notify_event', self._on_motion)

    @staticmethod
    def _is_dicom_file(file_path: str) -> bool:
        """Check if a file is a valid DICOM file by inspecting its header."""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(132)
                return b'DICM' in header
        except Exception:
            return False

    def _save_regions(self, image_shape: tuple[int, int]) -> None:
        """Save the currently selected regions to a JSON file, along with the image shape."""
        regions_data = {
            'shape': list(image_shape),
            'regions': self.selected_regions
        }
        with open(self.regions_file, 'w') as f:
            json.dump(regions_data, f)

    def _load_saved_regions(self, current_shape: tuple[int, int]) -> list[dict[str, int]]:
        """Load saved regions from the JSON file if the image shape matches."""
        if not os.path.exists(self.regions_file):
            return []
        with open(self.regions_file, 'r') as f:
            saved_data = json.load(f)
        if saved_data.get('shape') == list(current_shape):
            return saved_data.get('regions', [])
        return []

    def load_standard_image(self) -> None:
        """
        Load a standard image (JPEG/PNG), convert to grayscale, and display it.
        Also attempts to load any saved regions for the image shape.
        """
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png")]
        )
        if not file_path:
            return
        try:
            image_array = np.array(Image.open(file_path).convert('L'))
            self.image_data = image_array
            self.selected_regions = self._load_saved_regions(image_array.shape)
            self.display_image()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image: {str(e)}")

    def load_dicom_image(self) -> None:
        """
        Load a DICOM image, extract its pixel array, and display it.
        Also attempts to load any saved regions for the image shape.
        """
        file_path = filedialog.askopenfilename(
            filetypes=[("All Files", "*.*")]
        )
        if not file_path:
            return
        try:
            if not self._is_dicom_file(file_path):
                messagebox.showerror("Error", "Selected file is not a valid DICOM file")
                return
            ds = pydicom.dcmread(file_path)
            self.image_data = ds.pixel_array
            self.selected_regions = self._load_saved_regions(self.image_data.shape)
            self.display_image()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load DICOM image: {str(e)}")

    def add_manual_region(self) -> None:
        """
        Prompt the user to manually enter coordinates and size for a new region,
        add it to the selected regions, and update the display.
        """
        if self.image_data is None:
            messagebox.showwarning("Warning", "Load an image first")
            return

        x = simpledialog.askinteger(
            "Input", "Enter X coordinate:", parent=self.root,
            minvalue=0, maxvalue=self.image_data.shape[1]
        )
        if x is None:
            return

        y = simpledialog.askinteger(
            "Input", "Enter Y coordinate:", parent=self.root,
            minvalue=0, maxvalue=self.image_data.shape[0]
        )
        if y is None:
            return

        width = simpledialog.askinteger(
            "Input", "Enter Width:", parent=self.root,
            minvalue=1, maxvalue=self.image_data.shape[1] - x
        )
        if width is None:
            return

        height = simpledialog.askinteger(
            "Input", "Enter Height:", parent=self.root,
            minvalue=1, maxvalue=self.image_data.shape[0] - y
        )
        if height is None:
            return

        new_region = {'x': x, 'y': y, 'width': width, 'height': height}
        self.selected_regions.append(new_region)
        self._save_regions(self.image_data.shape)
        self.display_image()

    def display_image(self) -> None:
        """Display the current image and overlay all selected regions as rectangles."""
        self.ax.clear()
        self.ax.imshow(self.image_data, cmap='gray')

        for region in self.selected_regions:
            rect = Rectangle(
                (region['x'], region['y']),
                region['width'], region['height'],
                fill=False, edgecolor='red'
            )
            self.ax.add_patch(rect)

        self.canvas.draw()
        self.update_metrics_display()

    def _on_press(self, event) -> None:
        """Handle mouse press event for starting region selection."""
        if event.inaxes != self.ax:
            return
        self.selecting = True
        self.rect_start = (event.xdata, event.ydata)

    def _on_motion(self, event) -> None:
        """Handle mouse motion event for updating the selection rectangle."""
        if not self.selecting or event.inaxes != self.ax:
            return
        # Only update the rectangle patch, avoid full redraw
        if self.current_rectangle:
            try:
                self.current_rectangle.set_width(event.xdata - self.rect_start[0])
                self.current_rectangle.set_height(event.ydata - self.rect_start[1])
                self.current_rectangle.set_xy(self.rect_start)
            except Exception:
                # If patch is invalid, remove and recreate
                self.current_rectangle.remove()
                self.current_rectangle = Rectangle(
                    self.rect_start,
                    event.xdata - self.rect_start[0],
                    event.ydata - self.rect_start[1],
                    fill=False, edgecolor='red'
                )
                self.ax.add_patch(self.current_rectangle)
        else:
            self.current_rectangle = Rectangle(
                self.rect_start,
                event.xdata - self.rect_start[0],
                event.ydata - self.rect_start[1],
                fill=False, edgecolor='red'
            )
            self.ax.add_patch(self.current_rectangle)
        # Use draw_idle for non-blocking, batched redraw
        self.canvas.draw_idle()

    def _on_release(self, event) -> None:
        """Handle mouse release event to finalize and save the selected region."""
        if not self.selecting or event.inaxes != self.ax:
            return
        if len(self.selected_regions) >= 2:
            messagebox.showwarning("Warning", "You can only draw up to two boxes.")
            self.selecting = False
            if self.current_rectangle:
                self.current_rectangle.remove()
                self.current_rectangle = None
            # self.canvas.draw()  # replaced with draw_idle above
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
            self._save_regions(self.image_data.shape)
            self.display_image()
            self.update_metrics_display()

    def clear_regions(self) -> None:
        """Clear all selected regions and remove the saved regions file."""
        self.selected_regions.clear()
        if os.path.exists(self.regions_file):
            os.remove(self.regions_file)
        self.display_image()
        self.update_metrics_display()

    def calculate_metrics(self):
        """
        Calculate SNR for the first two selected regions and their CNR.
        Returns a tuple: (snr1, snr2, cnr), or (None, None, None) if not enough regions.
        """
        if self.image_data is None or len(self.selected_regions) < 2:
            return (None, None, None)

        region1, region2 = self.selected_regions[:2]

        roi1 = self.image_data[
            region1['y']:region1['y'] + region1['height'],
            region1['x']:region1['x'] + region1['width']
        ]
        roi2 = self.image_data[
            region2['y']:region2['y'] + region2['height'],
            region2['x']:region2['x'] + region2['width']
        ]

        signal1, noise1 = np.mean(roi1), np.std(roi1)
        signal2, noise2 = np.mean(roi2), np.std(roi2)

        snr1 = signal1 / noise1 if noise1 != 0 else 0
        snr2 = signal2 / noise2 if noise2 != 0 else 0

        pooled_std = np.sqrt((noise1 ** 2 + noise2 ** 2) / 2)
        cnr = abs(signal1 - signal2) / pooled_std if pooled_std != 0 else 0

        return (snr1, snr2, cnr)
    def update_metrics_display(self) -> None:
        """
        Update the SNR/CNR display label with the current metrics.
        """
        snr1, snr2, cnr = self.calculate_metrics()
        if snr1 is None or snr2 is None or cnr is None:
            self.metrics_label.config(
                text="Select two regions to calculate SNR and CNR."
            )
        else:
            self.metrics_label.config(
                text=f"SNR1: {snr1:.2f}    SNR2: {snr2:.2f}    CNR: {cnr:.2f}"
            )


    def copy_metrics_to_clipboard(self) -> None:
        """
        Copy the currently displayed SNR/CNR metrics to the clipboard.
        """
        metrics_text = self.metrics_label.cget("text")
        if not metrics_text.strip():
            messagebox.showinfo("Info", "No metrics to copy.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(metrics_text)
        self.root.update()  # Ensures clipboard is updated
        messagebox.showinfo("Copied", "Metrics copied to clipboard.")

def main() -> None:
    """Entry point for the application."""
    # Use ThemedTk if available for Material look
    if HAS_THEMES:
        root = ThemedTk(theme="arc")
    else:
        root = tk.Tk()
    app = MedSekhmet(root)
    root.mainloop()


if __name__ == "__main__":
    main()