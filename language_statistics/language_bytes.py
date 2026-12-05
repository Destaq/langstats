import os
import logging
import yaml
import random
import pkgutil

# the language types that are counted and drawn
CODE_TYPES = ("programming", "markup")


def form_language_dictionary() -> dict:
    # define languages and their associated extensions
    languages = pkgutil.get_data(__name__, "data/languages.yml")

    parsed_languages = yaml.load(languages, Loader=yaml.FullLoader)

    extensions_languages = {}
    filename_languages = {}
    for element in parsed_languages:
        try:
            for extension in parsed_languages[element]["extensions"]:
                # several languages can share an extension (.ts is both TypeScript and
                # Qt's XML translation files): a programming or markup language is never
                # displaced by a data or prose one, which would drop its files from the bar
                if (
                    extension in extensions_languages
                    and extensions_languages[extension][1] in CODE_TYPES
                    and parsed_languages[element]["type"] not in CODE_TYPES
                ):
                    continue
                extensions_languages[extension] = [
                    element,
                    parsed_languages[element]["type"],
                ]
                if "color" in parsed_languages[element]:
                    extensions_languages[extension].append(
                        parsed_languages[element]["color"]
                    )
                else:
                    # create random hex color if not present
                    extensions_languages[extension].append(
                        "#{:06x}".format(random.randint(0, 0xFFFFFF))
                    )

        except KeyError:  # no extensions provided only filename (will be in later update)
            pass

        try:
            for name in parsed_languages[element]["filenames"]:
                filename_languages[name] = [element, parsed_languages[element]["type"]]

                if "color" in parsed_languages[element]:
                    filename_languages[name].append(
                        parsed_languages[element]["color"]
                    )
                else:
                    # create random hex color if not present
                    filename_languages[name].append(
                        "#{:06x}".format(random.randint(0, 0xFFFFFF))
                    )

        except KeyError:
            pass

    return extensions_languages, filename_languages


# reproduced from Jean-François Fabre on Stack Overflow
# under creative commons license: https://stackoverflow.com/a/42720847/12876940
def scanrec(root, maximum_depth, exclude_dirs):
    rval = []

    depth = 0

    def do_scan(start_dir, output, d):
        for f in os.listdir(start_dir):
            if f not in exclude_dirs:  # as also includes dirs
                ff = os.path.join(start_dir, f)
                if os.path.isdir(ff):
                    if d < maximum_depth:
                        do_scan(ff, output, d + 1)

                else:
                    output.append(ff[len(os.getcwd()) + 1:])

    do_scan(root, rval, depth)
    return rval


def get_files(depth, exclude_dirs) -> list:
    # all files in the root directory and lower
    onlyfiles = scanrec(os.getcwd(), depth, exclude_dirs)

    return onlyfiles


# match the correct extension to its language
def add_bytes(language: str, color: str, path: str) -> None:
    """Add one file's size to its language's running total."""
    size = os.stat(path).st_size
    if size == 0:  # an empty file adds nothing and should not create an entry
        return
    if language not in files_bytes:
        files_bytes[language] = [0, color]
    files_bytes[language][0] += size


def match_language(filename: str, extension: str) -> dict:
    try:
        language, kind, color = extensions_languages[extension]
        if kind == "programming" or kind == "markup":
            add_bytes(language, color, filename + extension)
        else:
            logging.info(
                f"{filename + extension} has been excluded as it is not a programming or markup language file."
            )
    except KeyError:
        logging.info(f"The extension {extension} could not be found.")

    return files_bytes


# match the correct filename to its language
def match_filename(filename: str):
    try:
        language, kind, color = filenames_languages[os.path.basename(filename)]
        if kind == "programming" or kind == "markup":
            add_bytes(language, color, filename)
    # file is not a recognized file type (e.g. .DS_Store)
    except KeyError:
        pass

    return files_bytes


def read_file_data(depth, excludes, exclude_name, exclude_dirs) -> dict:
    onlyfiles = get_files(depth, exclude_dirs)
    files_bytes.clear()  # totals are per run
    for i in range(len(onlyfiles)):
        filename, file_extension = os.path.splitext(onlyfiles[i])
        if file_extension == '':
            # a file with no extension (Dockerfile, Makefile) is matched by its name,
            # unless that name was excluded
            if os.path.basename(filename) not in exclude_name:
                match_filename(filename)
        elif file_extension not in excludes:
            match_language(filename, file_extension)

    data = {k: v for k, v in reversed(sorted(files_bytes.items(), key=lambda x: x[1]))}

    return data


extensions_languages, filenames_languages = form_language_dictionary()
files_bytes = {}  # holds languages and bytes
