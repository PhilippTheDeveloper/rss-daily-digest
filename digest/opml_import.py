"""
OPML import utilities
"""
import xml.etree.ElementTree as ET
from typing import List


class OPMLImporter:
    """Import feeds from OPML files"""
    
    def import_feeds(self, opml_file: str) -> List[str]:
        """
        Import feed URLs from an OPML file.
        Returns a list of feed URLs.
        """
        try:
            tree = ET.parse(opml_file)
            root = tree.getroot()
            
            feeds = []
            
            # Find all outline elements with xmlUrl attribute
            for outline in root.iter():
                if outline.tag == 'outline' and 'xmlUrl' in outline.attrib:
                    feed_url = outline.attrib['xmlUrl']
                    if feed_url:
                        feeds.append(feed_url)
            
            return feeds
            
        except Exception as e:
            raise Exception(f"Could not parse OPML file '{opml_file}': {e}")
    
    def export_feeds(self, feeds: List[str], output_file: str, title: str = "RSS Feeds"):
        """
        Export a list of feeds to an OPML file.
        """
        root = ET.Element("opml")
        root.set("version", "1.0")
        
        head = ET.SubElement(root, "head")
        ET.SubElement(head, "title").text = title
        
        body = ET.SubElement(root, "body")
        
        for i, feed_url in enumerate(feeds):
            outline = ET.SubElement(body, "outline")
            outline.set("text", f"Feed {i+1}")
            outline.set("xmlUrl", feed_url)
            outline.set("type", "rss")
        
        tree = ET.ElementTree(root)
        tree.write(output_file, encoding='utf-8', xml_declaration=True)
