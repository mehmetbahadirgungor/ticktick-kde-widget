import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: compact
    property var widget

    Layout.minimumWidth: Kirigami.Units.iconSizes.medium + Kirigami.Units.smallSpacing * 2
    Layout.preferredWidth: Layout.minimumWidth
    Layout.minimumHeight: Layout.minimumWidth
    Layout.preferredHeight: Layout.minimumHeight

    function badgeCount() {
        var c = compact.widget ? compact.widget.counts : null;
        if (!c) {
            return 0;
        }
        var urgent = (c.today || 0) + (c.overdue || 0);
        return urgent > 0 ? urgent : (c.total || 0);
    }

    Kirigami.Icon {
        anchors.centerIn: parent
        width: Kirigami.Units.iconSizes.medium
        height: width
        source: "ticktick"
        fallback: "task-complete"
    }

    Rectangle {
        id: badge
        visible: compact.widget.loadedOnce && compact.badgeCount() > 0
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.rightMargin: Kirigami.Units.smallSpacing / 4
        anchors.topMargin: Kirigami.Units.smallSpacing / 4
        width: Math.max(height, badgeLabel.implicitWidth + Kirigami.Units.smallSpacing * 1.5)
        height: Math.max(Kirigami.Units.iconSizes.small * 0.8, badgeLabel.implicitHeight + 2)
        radius: height / 2
        color: ((compact.widget.counts.overdue || 0) > 0)
            ? Kirigami.Theme.negativeTextColor
            : Kirigami.Theme.highlightColor

        Text {
            id: badgeLabel
            anchors.centerIn: parent
            text: compact.badgeCount() > 99 ? "99+" : String(compact.badgeCount())
            color: "white"
            font.pointSize: Kirigami.Theme.smallFont.pointSize
            font.bold: true
        }
    }

    MouseArea {
        anchors.fill: parent
        onClicked: compact.widget.expanded = !compact.widget.expanded
    }
}
