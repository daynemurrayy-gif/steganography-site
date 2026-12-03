from dataclasses import dataclass
from drafter import *

@dataclass
class AnalysisRecord:
    analysis_name: str
    filename: str
    img_description: str
    message_found: bool
    extracted_message: str
    
@dataclass
class State:
    uploaded_image: Picture
    filename: str
    analysis_name: str
    img_description: str
    save_to_history: bool
    latest_result: AnalysisRecord
    history: list[AnalysisRecord]
    
    
def extract_message(image: Picture) -> str:
    """
    This function looks for a hidden message in an image that uses STEGO format.

    The message is read from the least significant bit of each RGB pixel value.
    The bits are grouped into bytes and decoded as characters
    until a null character ("\\0") is reached. A valid message must begin with
    "STEGO:" and also have a null terminator. Images that are bigger than 500,000 pixels
    are not analyzed.

    Args:
        image (Picture): The image to search for a hidden message.

    Returns:
        str: The hidden message without the "STEGO:" prefix or null terminator,
        or an empty string if no message is found or if the image is
        too big.
    """

    if image.width * image.height > 500000:
        return ""

    bits = ""

    for y in range(image.height):
        for x in range(image.width):
            pixel = image.get_pixel(x, y)

            bits += str(pixel[0] % 2)
            bits += str(pixel[1] % 2)
            bits += str(pixel[2] % 2)

    decoded_text = ""

    for i in range(0, len(bits) - 7, 8):
        byte = bits[i:i + 8]
        decoded_text += chr(int(byte, 2))

        if decoded_text.endswith("\0"):
            break

    if decoded_text.startswith("STEGO:") and "\0" in decoded_text:
        return decoded_text[6:decoded_text.index("\0")]

    return ""
    
@route
def index(state: State) -> Page:
    """
    This function displays the main homepage when the website first loads.

    Args:
        state (State): The current state of the website.

    Returns:
        Page: The homepage, as created by home_page.
    """
    return home_page(state)
    
@route
def home_page(state: State) -> Page:
    """
    This function displays the homepage with a welcome message and the main navigation buttons.

    Args:
        state (State): The current state of the website.

    Returns:
        Page: A page with an introduction to steganography and buttons for
        uploading an image or viewing analysis history.
    """
    return Page(state, [
        "Welcome to Murray's Steganography Image Analyzer!",
        "Discover secret messages within images that were hidden using Steganography (hiding secret data within files).",
        Button("Upload an Image", "upload_page"),
        Button("View Analysis History", "history_page")
    ])


@route
def upload_page(state: State) -> Page:
    """
    This function display the page where the user can choose an image to upload.

    The page explains the PNG and 500,000 pixel limits as well as that the
    analyzer only detects messages in STEGO format.

    Args:
        state (State): The current state of the website.

    Returns:
        Page: A page with a file upload field and buttons for uploading the
        image or returning home.
    """
    return Page(state, [
        "Upload an Image:",
        "Choose a PNG image from your computer (Note: Only PNG images are accepted).",
        "Important: Images must be 500,000 pixels or smaller.",
        "This analyzer looks for messages encoded using its supported STEGO format.",
        FileUpload("uploaded_image", accept=".png"),
        Button("Upload Image", "save_image"),
        Button("Back to Home", "home_page")
    ])


@route
def save_image(state: State,
               uploaded_image: Picture | None) -> Page:
    """
    This function saves the uploaded image to the state or reports that none were selected.

    Args:
        state (State): The current state of the website.
        uploaded_image (Picture | None): The image chosen by the user, or None
            if no file was selected.

    Returns:
        Page: The confirmation page if an image was uploaded, otherwise a page
        telling the user no image was selected with a button to try again.
    """

    if uploaded_image is None:
        return Page(state, [
            "No image was selected.",
            Button("Try Again", "upload_page")
        ])

    state.uploaded_image = uploaded_image
    state.filename = "Uploaded image"

    return confirmation_page(state)


@route
def confirmation_page(state: State) -> Page:
    """
    This function confirms that the image was uploaded and shows the user a preview.

    Args:
        state (State): The current state of the website, including the
            uploaded image.

    Returns:
        Page: A page displaying the uploaded image with buttons to continue to
        the settings, upload another image, or return home.
    """
    return Page(state, [
        "Image Successfully Uploaded!",
        state.uploaded_image,
        "Your image is ready for analysis.",
        Button("Continue to Settings", "settings_page"),
        Button("Upload Another Image", "upload_page"),
        Button("Back to Home", "home_page")
    ])

@route
def settings_page(state: State) -> Page:
    """
    This function displays the settings form for the image analysis.

    The form lets the user name the analysis, describe the image, and choose
    whether to save the analysis to the history. Fields are filled with the
    values currently stored in the state.

    Args:
        state (State): The current state of the website.

    Returns:
        Page: A page with a text box, text area, check box, and buttons for
        saving the settings or returning home.
    """
    return Page(state, [
        "Analysis Settings",
        "Give this analysis a name:",
        TextBox("analysis_name", state.analysis_name),
        "Add a description of the image (optional):",
        TextArea("img_description", state.img_description),
        "Save this analysis to your history:",
        CheckBox("save_to_history", state.save_to_history),
        Button("Save Settings", "save_settings"),
        Button("Back to Home", "home_page")
    ])

@route
def save_settings(state: State,
                  analysis_name: str,
                  img_description: str,
                  save_to_history: bool) -> Page:
    """
    This function saves the user's analysis settings to the state and displays it.

    Args:
        state (State): The current state of the website.
        analysis_name (str): The name the user gave this analysis.
        img_description (str): The user's optional description of the image.
        save_to_history (bool): Whether the analysis should be saved to the
            history.

    Returns:
        Page: A page showing the saved settings with buttons to continue to the
        analysis or go back to the settings.
    """
    state.analysis_name = analysis_name
    state.img_description = img_description
    state.save_to_history = save_to_history

    return Page(state, [
        "Settings Saved!",
        "Analysis Name: " + state.analysis_name,
        "Description: " + state.img_description,
        "Save to History: " + str(state.save_to_history),
        Button("Continue to Analysis", "analyze_image"),
        Button("Back to Settings", "settings_page")
    ])

@route
def history_page(state: State) -> Page:
    """
    This function displays all the user's saved analyses.

    For each saved analysis, the page shows the name, filename, and
    if a hidden message was found (plus the message if there was
    one). If the history is empty, a message will say so.

    Args:
        state (State): The current state of the website, including the history.

    Returns:
        Page: A page listing the saved analyses with buttons to clear the
        history or return home.
    """
    page_content = [
        "Analysis History",
        "Here are your previously saved analyses:"
    ]

    if len(state.history) == 0:
        page_content.append("You have no saved analyses yet.")

    for record in state.history:
        page_content.append("Analysis: " + record.analysis_name)
        page_content.append("Filename: " + record.filename)

        if record.message_found:
            page_content.append("Hidden message found!")
            page_content.append("Message: " + record.extracted_message)
        else:
            page_content.append("No supported hidden message detected.")

        page_content.append("--------------------")

    page_content.append(Button("Clear History", "clear_history"))
    page_content.append(Button("Back to Home", "home_page"))

    return Page(state, page_content)

@route
def clear_history(state: State) -> Page:
    """
    This function removes all saved analysises from the history.

    Args:
        state (State): The current state of the website.

    Returns:
        Page: A page confirming the history was cleared with buttons to view
        the history or return home.
    """
    state.history = []

    return Page(state, [
        "Your analysis history has been cleared.",
        Button("View History", "history_page"),
        Button("Back to Home", "home_page")
    ])

@route
def analyze_image(state: State) -> Page:
    """
    This function analyzes the uploaded image for a hidden message and records the result.

    If no image was uploaded, the user is asked to upload an image. Otherwise
    the message is extracted and a base name of "Untitled Analysis" is used if
    none was given. The result is stored as the latest result, and the result
    is added to the history if the user chooses to save it.

    Args:
        state (State): The current state of the website, including the
            uploaded image and analysis settings.

    Returns:
        Page: The results page if an image was analyzed, otherwise a page
        telling the user no image is available with a button to upload one.
    """
    if state.uploaded_image is None:
        return Page(state, [
            "No image is available to analyze.",
            Button("Upload an Image", "upload_page")
        ])

    extracted_message = extract_message(state.uploaded_image)
    message_found = extracted_message != ""

    if state.analysis_name == "":
        state.analysis_name = "Untitled Analysis"

    state.latest_result = AnalysisRecord(
        state.analysis_name,
        state.filename,
        state.img_description,
        message_found,
        extracted_message
    )

    if state.save_to_history:
        state.history.append(state.latest_result)

    return results_page(state)

@route
def results_page(state: State) -> Page:
    """
    This function displays the results of the most recent image analysis.

    The page shows the analysis name, the image description, whether a hidden
    message was found, and the extracted message/a comment saying noting was extracted.

    Args:
        state (State): The current state of the website, including the latest
            analysis result.

    Returns:
        Page: A results page with buttons to analyze another image, view the
        history, or return home.
    """
    if state.latest_result.message_found:
        result_text = "A supported hidden message was found!"
        message_text = state.latest_result.extracted_message
    else:
        result_text = "No supported hidden message was detected."
        message_text = "No message was extracted."

    return Page(state, [
        "Analysis Results",
        "Analysis Name: " + state.latest_result.analysis_name,
        "Image Description: " + state.latest_result.img_description,
        result_text,
        "Extracted Message:",
        message_text,
        Button("Analyze Another Image", "upload_page"),
        Button("View History", "history_page"),
        Button("Back to Home", "home_page")
    ])


start_server(State(None, "", "", "", False, None, []))
