
import hashlib
import io
import struct

from PIL import Image, UnidentifiedImageError


MAGIC = b"CQSTEG01"
HEADER_SIZE = 16
CHECKSUM_SIZE = 16
MAX_PIXELS = 12_000_000
MAX_MESSAGE_BYTES = 100_000


class StegoError(ValueError):
    pass


def load_png(image_bytes):
    if not image_bytes:
        raise StegoError("Please upload a PNG image.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            if source.format != "PNG":
                raise StegoError(
                    "Only PNG images are supported."
                )

            width, height = source.size

            if width * height > MAX_PIXELS:
                raise StegoError(
                    "Image is too large. Use an image "
                    "with 12 million pixels or fewer."
                )

            source.load()
            return source.convert("RGBA")

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError
    ) as error:
        raise StegoError(
            "The uploaded file is not a valid PNG image."
        ) from error


def message_capacity(image):
    width, height = image.size

    # Three usable channels per pixel: R, G and B.
    total_bytes = (width * height * 3) // 8

    return max(
        0,
        total_bytes - HEADER_SIZE - CHECKSUM_SIZE
    )


def bytes_to_bits(data):
    for byte in data:
        for position in range(7, -1, -1):
            yield (byte >> position) & 1


def bits_to_bytes(bits):
    result = bytearray()
    value = 0
    count = 0

    for bit in bits:
        value = (value << 1) | bit
        count += 1

        if count == 8:
            result.append(value)
            value = 0
            count = 0

    return bytes(result)


def extract_bits(image, number_of_bytes):
    required_bits = number_of_bytes * 8

    if required_bits > image.width * image.height * 3:
        raise StegoError(
            "Image does not contain enough data."
        )

    pixels = image.load()
    collected = []

    for y in range(image.height):
        for x in range(image.width):
            pixel = pixels[x, y]

            for channel in pixel[:3]:
                collected.append(channel & 1)

                if len(collected) == required_bits:
                    return bits_to_bytes(collected)

    raise StegoError("Unable to extract image data.")


def hide_message(image_bytes, secret_message):
    if not secret_message:
        raise StegoError(
            "Please enter a secret message."
        )

    message = secret_message.encode("utf-8")

    if len(message) > MAX_MESSAGE_BYTES:
        raise StegoError(
            "Message exceeds the 100 KB limit."
        )

    image = load_png(image_bytes)
    capacity = message_capacity(image)

    if len(message) > capacity:
        raise StegoError(
            f"Message requires {len(message)} bytes, "
            f"but this image supports only "
            f"{capacity} bytes."
        )

    checksum = hashlib.sha256(message).digest()[:16]

    payload = (
        MAGIC
        + struct.pack(">Q", len(message))
        + checksum
        + message
    )

    bit_iterator = iter(bytes_to_bits(payload))
    pixels = image.load()

    finished = False

    for y in range(image.height):
        if finished:
            break

        for x in range(image.width):
            red, green, blue, alpha = pixels[x, y]
            channels = [red, green, blue]

            for index in range(3):
                bit = next(bit_iterator, None)

                if bit is None:
                    finished = True
                    break

                channels[index] = (
                    channels[index] & 0xFE
                ) | bit

            pixels[x, y] = (
                channels[0],
                channels[1],
                channels[2],
                alpha
            )

            if finished:
                break

    output = io.BytesIO()
    image.save(output, format="PNG")
    output.seek(0)

    return output


def reveal_message(image_bytes):
    image = load_png(image_bytes)

    if image.width * image.height * 3 < HEADER_SIZE * 8:
        raise StegoError(
            "Image is too small to contain a message."
        )

    header = extract_bits(image, HEADER_SIZE)

    if header[:8] != MAGIC:
        raise StegoError(
            "No CipherQuest hidden message found."
        )

    message_length = struct.unpack(
        ">Q", header[8:16]
    )[0]

    if (
        message_length > MAX_MESSAGE_BYTES
        or message_length > message_capacity(image)
    ):
        raise StegoError(
            "Hidden message length is invalid."
        )

    payload = extract_bits(
        image,
        HEADER_SIZE + CHECKSUM_SIZE + message_length
    )

    checksum = payload[16:32]
    message = payload[32:]

    actual_checksum = hashlib.sha256(
        message
    ).digest()[:16]

    if checksum != actual_checksum:
        raise StegoError(
            "Message integrity check failed. "
            "The image may have been modified."
        )

    try:
        return message.decode("utf-8")
    except UnicodeDecodeError as error:
        raise StegoError(
            "Hidden message is not valid UTF-8 text."
        ) from error
