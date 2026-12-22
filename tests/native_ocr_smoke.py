"""Fixed synthetic PNG generated with DejaVu Sans. No external files or providers."""
from base64 import b64decode
from backend.app.services.media import extract_image

fixture = b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAA4QAAAC0AQAAAADkp9+mAAADjElEQVR4nO3aTW6bQBTA8f9gZCO1UkdqF1minqDLLKqK3iTX'
    '6KLRJBfoFXIUuusxiJRFlrjqAixguhhsBschGWxZqvreioc9/GCYTyfKct5YR2cGQUQRRRRRRBFFFFFEEUUUUUQRRRRRRBFF'
    'FFHEf1a85eczX61ToNUnF18f6xio1TzxFmwSUKqOAd0aSEhniaGRADXc0cLjOcQaoIISoDmHuI0/AN35xFUFLJrQP9HME1cA'
    'l8sOPi+MOYdYAeTKonKywLKzxBWAAkPEmXoHwJL+8fJziQlgAB1Y7qjekc4pNBLvdX/Qxv5pl90A9gRTzegS6e/+4KE1QJ1y'
    'Q6t5aA333w2wsdlJRYs17uiOO3CjWNNnfwAeKY4W/erb7NqdoXSfGftNu6wEKCgX+1coszDRf8aK/hFs38fxsgIg98/PDF8s'
    '3xUlAJ2qvBnBZXkHcD2aKQoDwfXs12rx6cIdNMtlB+5Bqz5bKMDY6Mf+FXITJo7aaha7SqsSZYEIm+SkLnsL2AVXIwywN2Fg'
    'L1qlIsjN1tf4N64xh4cWBXUU2kX97yuUe01l6s8IQ9bFY9iAe/i54u3+1ZqOvi0ZN6Il+OsvNwKN7iFQHCIjBRR8gKzPnoZb'
    'bxy5sroOKdvEAJtZorK2w+56SmH8Wc9lGdDoceEEVt2p1jka4LqhLAz+u/L7b6UBdcw6p1Zqv/THqbJlCnCVzxdDowBAFycU'
    'LZOrmDwDCNmvwPi9PImsoprYOxnXaMow8YVa/TrxmXU3M3nPL4gra0M2Ed28NjBdyjAa0sfRhD7dK8S0pHn+C1Vom3kqDvO7'
    '2TYHY/xsHKU+VhxaZQredDVkcenvT4v0WPFA5EyMmnn2/GcT4b/9oaHmbjzR93yJd9l+9N3xmF254blkm1Xe6tFu34KeL+5q'
    'UBf+4DZkUeO1oW2NhK5gfTEz2yoqR49YHuyUTQQ02xlknsgdvwBIKldlSUSa7DJQrduPAFDFQIt3JlxMH/utU7zZeOe9zLjp'
    't1Wt6qdT3ZpsvqjrPots4rVhP7vZH9nW8cQ4+KK4G7XUaNbzsuzAbBj6U6AvLnfd07gmH8dovcuA9EBXWB4hKsOlO7oa7S+G'
    '7GJ/5bqEi0BR+cPY+n3fO+o3/kgyZHaxP4Hep4Grx7WS/3wWUUQRRRRRRBFFFFFEEUUUUUQRRRRRRBFFFFFEEUUUUUQRRRRR'
    'RBFFFPG/Ef8CNlYIkwyc7vsAAAAASUVORK5CYII='
)
result = extract_image(fixture, 'eng', '.png')
assert 'Hello' in result and '123' in result, repr(result)
print('Native Tesseract OCR smoke passed')
