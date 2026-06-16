const express = require('express');
const path = require('path');
const app = express();

// 1. Serve static files for the GUI from a 'public' folder
app.use(express.static(path.join(__dirname, 'public')));

// 2. Middleware to ensure API responses are JSON
app.use('/v1.0', (req, res, next) => {
    res.setHeader('Content-Type', 'application/json');
    next();
});

// 3. GUI Route
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// 4. Discovery Route
app.get('/v1.0/', (req, res) => {
    res.json({
        "Version": "1.0.0",
        "SourceConfiguration": { "ContentUrl": "https://localhost/v1.0/" },
        "Links": {
            "Self": { "Href": "https://localhost/v1.0/" },
            "ManifestSearch": { "Href": "https://localhost/v1.0/manifests" },
            "PackageManifest": { "Href": "https://localhost/v1.0/manifests/{PackageIdentifier}/{PackageVersion}" }
        }
    });
});

// 5. Source Information
app.get('/v1.0/information', (req, res) => {
    res.json({ "SourceIdentifier": "MyPrivateRepo", "ServerVersion": "1.0.0" });
});

// 6. Manifest Search
app.get('/v1.0/manifests', (req, res) => {
    res.json({
        "Data": [
            { "PackageIdentifier": "MyCompany.App", "PackageVersion": "1.0.0" }
        ]
    });
});

// 7. Manifest Fetching
app.get('/v1.0/manifests/:id/:version', (req, res) => {
    res.json({
        "PackageIdentifier": req.params.id,
        "PackageVersion": req.params.version,
        "DefaultLocale": "en-US",
        "ManifestType": "singleton",
        "ManifestVersion": "1.1.0",
        "PackageName": "My Awesome App",
        "Publisher": "MyCompany",
        "Installers": [{
            "InstallerUrl": "https://localhost/myapp.exe",
            "InstallerSha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        }]
    });
});

app.listen(3000, () => console.log('WinGet API & GUI active on port 3000'));