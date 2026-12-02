
import os
from pypdf import PdfReader, PdfWriter
from pathlib import Path

import tqdm
import pdfkit
import shutil
import pandoc

# OPTIONS --------------------------------------------------------------------------------------------------------------------------------------------------------------

# Will make sure experiments always start on an even page when set to True
PRINT_TWO_SIDED = True  
# Name for the output pdf file
OUTPUT_FILENAME = "winter_tour_2026.pdf"
# Will save the file to disk when set to True
WRITE_OUTPUT_FILE = True
# set False for debugging purposes. then delete it manually before running the code again
DELETE_TEMP_DIRECTORY = True  

# EXPERIMENTS SELECTION ------------------------------------------------------------------------------------------------------------------------------------------------

# Set to 'True' to print all experiments except what is explicitly excluded
PRINT_ALL_EXPERIMENTS = False
# Set to a list of experiments that you want to include
INCLUDED_EXPERIMENTS = ["A Bug's Life", "Animal Cognition", "Animal skulls (including primate skulls)", "Arch Bridge", "Skeleton and bones", "Brain Model ft. Pipecleaner Neurons", "Bubbly crystals", "Build a penguin", "Cantilever bridges", "Carbonated ocean", "Microbes, bacteria, viruses and parasites", "Electrolysis", "Exercise and Heart rate, Stethoscopes and Heart Model", "Exoplanets", "Hot air balloons", "Microscopes & Cells", "Mini explosions", "Organ vest", "Platonic solids", "Polarisation", "Red Cabbage", "Rocks and fossils", "Scale of the solar system", "Seeing Sound", "Spinny Chair", "Tree", "Vacuum Bazooka"]
# Set to a list of experiments that you want to exclude
EXCLUDED_EXPERIMENTS = ["Use of active expression handsets"]

# FILTERS --------------------------------------------------------------------------------------------------------------------------------------------------------------

# Hands-on (not demo) experiments we can do at CBS
def CBS_FILTER(experiment):
    return ("minor repairs needed" in experiment.tags or "active" in experiment.tags) and not ("talk" in experiment.tags or "tour only" in experiment.tags)

def DEFAULT_FILTER(experiment):
    return True

# Set FILTER to the filter you want to use
FILTER = DEFAULT_FILTER

# EXPERIMENT -------------------------------------------------------------------------------------------------------------------------------------------------------------

class Experiment:
    def __init__(self, name, text):
        self.name = name
        self.tags = self._extract_tags(name, text)
        self.text = text

    def _extract_tags(self, name, text):
        cleaned = []

        _, _, rest = text.partition("<!--- Start Tags (DO NOT REMOVE THIS COMMENT) --->")
        tags, _, rest = rest.partition("<!--- End Tags (DO NOT REMOVE THIS COMMENT) --->")
        if not tags: raise Exception(f"Tags are malformed in experiment {name}!")

        tags = tags.split("\n")
        for tag in tags:
            if tag.startswith("**"):
                cleaned.append(tag.split("**")[1].lower())
            
        return cleaned

# MAIN -------------------------------------------------------------------------------------------------------------------------------------------------------------------

def main():
    all_experiments = dict()
    # recursively find all .md files (experiments) in "Experiments" directory ------------------------------
    for p in Path("Experiments").rglob("*"):
        if p.is_file() and p.suffix.lower() == ".md":
            all_experiments[p.stem.lower()] = Experiment(p.stem.lower(), p.read_text(encoding="utf-8"))

    # filter experiments -----------------------------------------------------------------------------------
    included_experiments = [e.lower() for e in INCLUDED_EXPERIMENTS]
    excluded_experiments = [e.lower() for e in EXCLUDED_EXPERIMENTS]
    if PRINT_ALL_EXPERIMENTS:
        for e in excluded_experiments:
            if e not in all_experiments.keys():
                raise Exception(f"Excluded experiment {e} was not found! Did you enter the name correctly?")
            else:
                all_experiments.pop(e)
    else:
        kept_experiments = dict()
        for e in included_experiments:
            if e not in all_experiments.keys():
                raise Exception(f"Included experiment {e} was not found! Did you enter the name correctly?")
            else:
                kept_experiments[e] = all_experiments[e]
        all_experiments = kept_experiments
    all_experiments = {k:v for k, v in all_experiments.items() if FILTER(v)}

    print(f"Found a total of {len(all_experiments)} risk assessments to export:")
    for e in all_experiments.keys():
        print(e)

    # create temp folder ------------------------------------------------------------------------------------
    if os.path.isdir("temp"):
        raise Exception("'temp' already exists in the current working directory! Aborting")
    else:
        os.makedirs("temp")
        os.makedirs("temp/Images")

        for dirpath, _, files in os.walk("Experiments"):
            # Skip the rest of this iteration if the folder is not an image folder
            if not dirpath.endswith("Images"):
                continue

            for file in files:
                file_path = os.path.join(dirpath, file)
                shutil.copy(file_path, "temp/Images")


        # Copy the CHaOS logo into the temp folder in order for the below md to work
        shutil.copy("CHaOS_Logo.svg", "temp/Images")

        # Markdown (md) code to insert the CHaOS logo
        logo_md = '<img src="./Images/CHaOS_Logo.svg" style="width:5cm"> \n\n'

    # render pdfs ---------------------------------------------------------------------------------------------
    errors = []
    for name, experiment in tqdm.tqdm(all_experiments.items()):
        try:
            doc = pandoc.read(logo_md + experiment.text, format="markdown")
            pandoc.write(
                doc,
                f"temp/{name}.html",
                format="html",
                options=[
                    "-c pdf_format.css",
                    "--webtex=https://latex.codecogs.com/svg.image?",
                    "--standalone",
                ],
            )

            pdfkit.from_file(
                f"temp/{name}.html",
                f"temp/{name}.pdf",  # css='pdf_format.css',
                options={
                    "encoding": "UTF-8",
                    "enable-local-file-access": None,
                    "user-style-sheet": "pdf_format.css",
                },
            )

        except Exception as e:
            errors.append(
                f'''The script encountered the error 
                
                {str(e).split(":")[2].strip()} 
                
                when converting the risk assessment for the {name}. This is often caused by an image linked in the Markdown which does not exist or is not in the correct location. While there may still be a PDF output for this, you should check there are no errors and correct the risk assessment.'''
            )

        os.remove(f'temp/{name}.html')

    if WRITE_OUTPUT_FILE:
        writer = PdfWriter()
        for name in all_experiments.keys():
            reader = PdfReader(f"temp/{name}.pdf")
            writer.append(reader)
            if PRINT_TWO_SIDED and (len(reader.pages) % 2 == 1):
                writer.add_blank_page()

        writer.write(OUTPUT_FILENAME)

    if DELETE_TEMP_DIRECTORY:
        # Delete the temp folder (and everything in it)
        shutil.rmtree("temp")


    print(f"{len(errors)} experiment(s) had errors in their conversion.")

if __name__ == "__main__":
    main()
