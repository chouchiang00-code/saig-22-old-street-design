"""Isolated VTracer file API. Only reads one locally quantized PNG in a private temporary folder."""
import sys

def main():
    import vtracer
    # The 0.6.15 CPython 3.14 Windows wheel does not safely accept kwargs.
    # File API positional order: colour, layering, mode, speckle, colour precision, layer diff,
    # corner, length, iterations, splice, path precision. Tested with CP312 and CP314.
    vtracer.convert_image_to_svg_py('source.png','paths.svg','color','stacked','spline',
        5 if sys.argv[1]=='main' else 4,7,18,66,4.6,8,45,2)

if __name__=='__main__':main()
