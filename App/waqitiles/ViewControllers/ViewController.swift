import MapKit
import UIKit

class POIAnnotationView: MKAnnotationView {}

class ViewController: UIViewController, MKMapViewDelegate {
    let defaults = UserDefaults()
    // privacy policy
    @IBOutlet weak var privacyBtn: UIButton!
    @IBAction func showPrivacyPolicy(sender: UIButton) {
        let url = URL(string: AppConstants.privacyURL)!
        UIApplication.shared.open(url)
    }
    
    @IBOutlet weak var aboutBtn: UIButton!
    @IBAction func showAbout(sender: UIButton) {
        let url = URL(string: AppConstants.aboutURL)!
        UIApplication.shared.open(url)
    }
    
    @IBOutlet weak var mapView: MKMapView!


    // amount to inset overlay from the map edge.
    let standardPadding = UIEdgeInsets(top: 20, left: 20, bottom: 20, right: 20)
    // Washington D.C.
    let initialRegion = MKCoordinateRegion(center: CLLocationCoordinate2D(latitude: 38.9, longitude: -77.03), span: MKCoordinateSpan(latitudeDelta: 4, longitudeDelta: 4))
    
    override func viewDidLoad() {
        super.viewDidLoad()
        mapView.delegate = self
        mapView.preferredConfiguration = MKStandardMapConfiguration(emphasisStyle: .muted)
        mapView.showsUserLocation = false
        mapView.showsTraffic = false
        mapView.showsScale = true
        mapView.showsCompass = true
        mapView.cameraZoomRange = MKMapView.CameraZoomRange(
                    minCenterCoordinateDistance: 30000, // Minimum zoom value
                    maxCenterCoordinateDistance: 10000000) // Max zoom value
        mapView.setRegion(initialRegion, animated: true)
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        removeOverlays()
        displayTiles()
        loadMapcenterCoordinate()
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        saveMapCenterCoordinate()
    }
    
    override func traitCollectionDidChange(_ previousTraitCollection: UITraitCollection?) {
        // Redraw overlays if device changes between light and dark.
        if traitCollection.userInterfaceStyle != previousTraitCollection?.userInterfaceStyle {
            removeOverlays()
            displayTiles()
        }
    }

    func removeOverlays() {
        let currentOverlays = mapView.overlays
        mapView.removeOverlays(currentOverlays)
    }

    func saveMapCenterCoordinate() {
        let centerCoordinate = mapView.centerCoordinate
        let lastLatitude = centerCoordinate.latitude
        let lastLongitude = centerCoordinate.longitude
        let lastZoomLevel = getZoomLevel()
        defaults.set(lastLatitude, forKey: "lastLatitude")
        defaults.set(lastLongitude, forKey: "lastLongitude")
        defaults.set(lastZoomLevel.0, forKey: "zoomLongitude")
        defaults.set(lastZoomLevel.1, forKey: "zoomLatitude")
    }

    func loadMapcenterCoordinate() {
        let lastLatitude = defaults.double(forKey: "lastLatitude")
        let lastLongitude = defaults.double(forKey: "lastLongitude")
        let newCoordinate = CLLocationCoordinate2D(latitude: lastLatitude, longitude: lastLongitude)
        let lastZoomLat = defaults.double(forKey: "zoomLatitude")
        let lastZoomLong = defaults.double(forKey: "zoomLongitude")
        if lastLatitude != 0.0 || lastLongitude != 0.0 {
            mapView.setRegion(MKCoordinateRegion(center: newCoordinate, span: MKCoordinateSpan(latitudeDelta: lastZoomLat, longitudeDelta: lastZoomLong)), animated: true)
        }
    }
    
    func getZoomLevel() -> (Double, Double) {
        let zoomLongDelta = mapView.region.span.longitudeDelta
        let zoomLatDelta = mapView.region.span.latitudeDelta
        return (zoomLongDelta, zoomLatDelta)
    }
}
