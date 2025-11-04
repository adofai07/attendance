import cv2
import qrcode
from datetime import datetime
import time
# Import PIL (Pillow) libraries for drawing text on the image
from PIL import Image, ImageDraw, ImageFont
import os
import subprocess
import platform
import time
from datetime import timedelta

# --- Configuration ---
NEW_QR_FILENAME = "qrcode.png" # Changed to a fixed filename
DETECTED_FRAME_FILENAME = "detected_frame.png" # Filename for the saved frame
QR_ERROR_CORRECTION = qrcode.constants.ERROR_CORRECT_L
QR_BOX_SIZE = 10
QR_BORDER = 4

def main():
    """
    Main function to scan for a QR code from the webcam,
    save the detection frame, and generate a new QR code
    with a timestamp written on it.
    """
    
    # 1. Initialize the webcam
    # VideoCapture(0) usually refers to the default built-in webcam
    print("Initializing webcam...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        print("Please ensure a webcam is connected and drivers are installed.")
        return

    # 2. Initialize the OpenCV QR Code detector
    detector = cv2.QRCodeDetector()

    print("Scanning for QR code... Press 'q' to quit.")
    print("Please hold a QR code steady in front of the camera.")
    
    decoded_data = None
    detected_frame = None # Variable to store the frame with the QR code
    
    # 3. Start the scanning loop
    while True:
        # Capture frame-by-frame
        ret, frame = cap.read()
        
        if not ret:
            print("Error: Can't receive frame from webcam. Exiting...")
            break

        # 4. Try to detect and decode a QR code in the frame
        # data will be the string, bbox will be the coordinates
        data, bbox, _ = detector.detectAndDecode(frame)

        # If a QR code is detected (data is not empty)
        if data:
            print(f"\n--- QR Code Detected! ---")
            print(f"Original Data: {data}")
            decoded_data = data
            detected_frame = frame.copy() # Save the current frame
            
            # Draw a bounding box around the detected QR code (optional)
            if bbox is not None:
                # Ensure bbox is a numpy array of the correct shape for polylines
                try:
                    points = bbox[0].astype(int)
                    cv2.polylines(frame, [points], True, (0, 255, 0), 3)
                    
                    # Display the frame with the bounding box briefly
                    cv2.imshow('QR Code Scanner', frame)
                    cv2.waitKey(1000) # Show for 1 second
                    
                except Exception as e:
                    print(f"Could not draw bounding box: {e}")
                    
            break # Exit the loop once a QR code is found

        # Display the live webcam feed
        cv2.imshow('QR Code Scanner', frame)

        # 5. Check for 'q' key press to quit
        if cv2.waitKey(1) == ord('q'):
            print("\nScan cancelled by user.")
            break

    # 6. Release webcam and close all OpenCV windows
    print("Closing webcam...")
    cap.release()
    cv2.destroyAllWindows()
    
    # 6.5. Save the detected frame if one was captured
    if detected_frame is not None:
        try:
            cv2.imwrite(DETECTED_FRAME_FILENAME, detected_frame)
            print(f"Successfully saved QR code detection frame as: {DETECTED_FRAME_FILENAME}")
        except Exception as e:
            print(f"Error saving detected frame: {e}")
    
    # Give windows time to close
    time.sleep(0.5)

    # 7. Generate new QR code if data was found
    if decoded_data:
        try:
            # Get current timestamp
            now = datetime.now() - timedelta(seconds=2)
            timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")
            
            # Combine original data with the timestamp
            new_qr_content = f"Original Data: {decoded_data}\nScanned On: {timestamp_str}"
            
            print(f"Generating new QR code with content:\n{new_qr_content}")

            # 8. Configure the new QR code generator
            qr = qrcode.QRCode(
                version=1, # Auto-detect version
                error_correction=QR_ERROR_CORRECTION,
                box_size=QR_BOX_SIZE,
                border=QR_BORDER,
            )
            
            # Add the data
            qr.add_data(decoded_data)
            qr.make(fit=True)

            # Create the image (black fill, white background)
            img = qr.make_image(fill_color="black", back_color="white")

            # --- Add timestamp text directly to the image ---
            
            # Convert to RGBA mode to allow drawing
            img_rgba = img.convert("RGBA")
            draw = ImageDraw.Draw(img_rgba)
            
            # Try to load a font, fall back to default
            font = None
            font_size = 20 # Try this font size
            try:
                # Try common fonts
                font = ImageFont.truetype("SourceSerif4_18pt-Bold.ttf", size=font_size)
            except IOError:
                print("SourceSerif4_18pt-Bold.ttf not found.")
                try:
                    font = ImageFont.truetype("DejaVuSans.ttf", size=font_size)
                    print("Using DejaVuSans.ttf.")
                except IOError:
                    print("DejaVuSans.ttf not found. Using default PIL font (may be small).")
                    font = ImageFont.load_default()

            # Get image and text dimensions
            img_width, img_height = img_rgba.size
            
            text_width = 0
            text_height = 0
            
            if hasattr(font, 'getbbox'):
                # For TrueType fonts (e.g., arial.ttf)
                text_bbox = draw.textbbox((0, 0), timestamp_str, font=font)
                text_width = text_bbox[2] - text_bbox[0]
                text_height = text_bbox[3] - text_bbox[1]
            else:
                # Fallback for default BitmapFont
                text_width, text_height = draw.textsize(timestamp_str, font=font)
            
            # Calculate position (centered in the bottom border)
            border_pixels = QR_BORDER * QR_BOX_SIZE
            
            text_x = (img_width - text_width) / 2
            text_y = img_height - border_pixels + (border_pixels - text_height) / 2 - 10

            # Basic check to make sure it's not off-screen
            if text_y < 0: text_y = 0
            if text_x < 0: text_x = 0
            
            if text_height > border_pixels:
                print("Warning: Timestamp text is taller than the QR border.")
                print("Placing it at the bottom edge. It may overlap the code.")
                text_y = img_height - text_height - 5 # 5px padding from bottom

            print(f"Drawing timestamp '{timestamp_str}' at ({text_x:.0f}, {text_y:.0f})")
            
            # Draw the text (black color)
            draw.text((text_x, text_y), timestamp_str, font=font, fill=(0, 0, 0, 255))
            # -------------------------------------------------

            # 9. Save the new QR code image
            output_filename = NEW_QR_FILENAME # Use the fixed filename
            img_rgba.save(output_filename) # Save the modified image

            print(f"\n--- Success! ---")
            print(f"Generated new QR code and saved as: {output_filename}")
            
            # 10. (Optional) Try to display the new QR code
            try:
                ...
                # print("Displaying generated QR code...")
                # img_rgba.show() # Show the modified RGBA image
            except Exception as e:
                print(f"Could not automatically display image (this is OK): {e}")
                print(f"You can find the file at: {output_filename}")

        except Exception as e:
            print(f"\nAn error occurred while generating the new QR code: {e}")
    else:
        print("No QR code was successfully decoded.")

if __name__ == "__main__":
    main()

    def _open_image_file(path):
        if not os.path.exists(path):
            return False
        system = platform.system()
        try:
            if system == "Windows":
                os.startfile(path)
            elif system == "Darwin":
                subprocess.run(["open", path], check=False)
            else:
                subprocess.run(["xdg-open", path], check=False)
            return True
        except Exception:
            return False

    # Try to open the generated QR first, then the detected frame
    for candidate in (NEW_QR_FILENAME, DETECTED_FRAME_FILENAME):
        if _open_image_file(candidate):
            print(f"Opened image: {candidate}")
            break
    else:
        print("No image file found to open.")
    time.sleep(0.5)