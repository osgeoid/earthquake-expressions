from qgis.core import qgsfunction

POINTS = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
          'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']


@qgsfunction(group='Earthquakes')
def compass_degrees(point):
    """
    Turns a compass point, such as NW, into degrees clockwise from north.
    <h4>Example</h4>
    <ul><li>compass_degrees('NW') &rarr; 315</li></ul>
    """
    if str(point).upper() not in POINTS:
        return None
    return POINTS.index(str(point).upper()) * 22.5
