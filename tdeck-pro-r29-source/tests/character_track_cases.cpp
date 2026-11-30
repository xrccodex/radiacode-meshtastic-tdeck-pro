// Included in the native recorder test alongside the real SD exporter and character history.
#include "Preferences.h"
#include <filesystem>
#include <string>

int checkCharacterTracks(const std::string &phase)
{
    using namespace radiacode;
    constexpr uint32_t start = 1800000000;
    const double leg = Track::distanceMetres({start, 0, 100000, 5}, {start + 2, 0, 101000, 5});
    GPS receiver;
    gps = &receiver;
    receiver.speed = 3;
    auto point = [&](uint32_t epoch, int longitude) {
        clockNow += 2000;
        receiver.point = {epoch, 100, 3, 0, longitude};
        receiver.at = clockNow;
        currentReading.receivedAt = clockNow;
        recordFix();
    };
    auto expect = [&](uint8_t id, unsigned legs) {
        const auto stats = care::visit(id, care::Interaction::Browse);
        assert(stats.available && std::abs(stats.trackMetres - legs * leg) < 1e-6);
    };
    auto exportAll = [&]() {
        assert(trackStatus().state == TrackState::Exporting);
        for (unsigned i = 0; i < 30 && trackStatus().state == TrackState::Exporting; ++i)
            exporter.advance();
        assert(trackStatus().state == TrackState::Idle);
    };
    currentReading.link = Link::Connected;
    std::strcpy(currentReading.serial, "RC-103-123456");
    currentReading.cps = 8.5f;
    currentReading.doseRateUSvH = .125f;
    if (phase == "walk") {
        assert(care::select(1));
        toggleRecording();
        assert(trackStatus().state == TrackState::Recording);
        point(start, 100000);       expect(1, 0);
        point(start + 2, 101000);   expect(1, 1);
        recordFix(); // The same reading cannot produce a second point.
        receiver.fix = false; point(start + 4, 102000);
        receiver.fix = true; currentReading.link = Link::Off; point(start + 6, 103000);
        currentReading.link = Link::Connected;
        assert(trackStatus().points == 2);
        point(start + 15, 108000);  expect(1, 1); // First point after a gap starts a new segment.
        point(start + 17, 109000);  expect(1, 2);
        assert(care::select(2));
        point(start + 19, 110000);  expect(2, 0);
        point(start + 21, 111000);  expect(2, 1);
        care::recordDoseRate(2, 2.75f);
        care::visit(2, care::Interaction::Pat);
        assert(care::reset(2));     expect(2, 0);
        point(start + 23, 112000);  expect(2, 0);
        point(start + 25, 113000);  expect(2, 1);
        assert(care::select(1));
        point(start + 27, 114000);  expect(1, 2);
        point(start + 29, 115000);  expect(1, 3);
        assert(trackStatus().points == 10 && trackStatus().pending);
        assert(trackStatus().metres == static_cast<uint32_t>(8 * leg + .5));
        // Exit with the active journal to exercise a restart before the user stops the track.
    } else if (phase == "partial") {
        expect(1, 0); expect(2, 0);
        Preferences::blockedKey = "c2";
        recoverTrack(); exportAll();
        assert(trackStatus().pending && std::strstr(trackStatus().message, "Retry character distance"));
        expect(1, 3); expect(2, 0);
    } else if (phase == "retry") {
        expect(1, 3); expect(2, 0);
        recoverTrack(); exportAll();
        expect(1, 3); expect(2, 1);
        assert(!trackStatus().pending && trackStatus().points == 10);
        assert(trackStatus().metres == static_cast<uint32_t>(8 * leg + .5));
    } else if (phase == "second") {
        expect(1, 3); expect(2, 1);
        toggleRecording();
        point(start + 80, 400000); expect(1, 3); // No bridge across tracks.
        point(start + 82, 401000); expect(1, 4);
        toggleRecording(); exportAll();
        expect(1, 4); expect(2, 1);
        assert(!trackStatus().pending && trackStatus().points == 2);
    } else if (phase == "failed-write") {
        expect(1, 4); expect(2, 1);
        toggleRecording();
        std::filesystem::create_directory(journalPath);
        point(start + 100, 600000);
        assert(trackStatus().state == TrackState::Idle && trackStatus().points == 0);
        expect(1, 4); expect(2, 1);
        std::filesystem::remove(journalPath);
    } else return 2;
    return 0;
}
