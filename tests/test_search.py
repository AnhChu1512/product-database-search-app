from app.search.search_engine import search_by_text

from app.search.search_engine import (
    search_by_text,
    search_by_code,
    search_products,
)

from app.search.search_engine import get_product_details

def show_results(search_term):

    print("\n" + "=" * 60)
    print(f"SEARCH: {search_term}")
    print("=" * 60)

    results = search_by_text(search_term)

    if not results:
        print("No results found.")
        return

    for row in results:

        print(f"\nProduct code: {row['product_code']}")
        print(f"Name:         {row['name']}")
        print(f"Description:  {row['description']}")
        print(f"Price:        {row['price']} {row['currency']}")
        print(f"Origin:       {row['origin']}")
        print(f"Source:       {row['file_name']}")
        print(f"Sheet:        {row['sheet_name']}")
        print(f"Row:          {row['row_number']}")

    print(f"\nTotal matches: {len(results)}")


def run_tests():

    # Exact word in product name
    show_results("Widget")

    # Partial word
    show_results("Wid")

    # Word from description
    show_results("industrial")

    # Partial description word
    show_results("indust")

    # Something that should not exist
    show_results("BananaSpaceship")

    show_results("Pressure")


if __name__ == "__main__":
    run_tests()

def test_combined_search():

    print("\n")
    print("=" * 60)
    print("COMBINED PRODUCT SEARCH")
    print("=" * 60)

    search_terms = [
        "",
        "abc123",
        "ABC123",
        "ABC",
        "Wid",
        "Widget",
        "indust",
        "Pressure",
        "BananaSpaceship",
    ]

    for term in search_terms:
        print(f"\nSearching for: {term}")
        print("-" * 40)

        results = search_products(term)

        if not results:
            print("No products found.")
            continue

        for row in results:
            print(
                f"Code: {row['product_code']} | "
                f"Name: {row['display_name']} | "
                f"Matched by: {row['matched_by']}"
            )

def test_product_details():

    print("\n")
    print("=" * 60)
    print("PRODUCT DETAILS TEST")
    print("=" * 60)

    results = search_products("ABC123")

    if not results:
        print("ABC123 was not found.")
        return

    product_id = results[0]["product_id"]

    records = get_product_details(product_id)

    print(f"\nProduct ID: {product_id}")

    for row in records:

        print("\n" + "-" * 50)

        print(f"Code:        {row['product_code']}")
        print(f"Name:        {row['name']}")
        print(f"Description: {row['description']}")
        print(f"Price:       {row['price']} {row['currency']}")
        print(f"Origin:      {row['origin']}")

        print(f"Source:      {row['file_name']}")
        print(f"Source code: {row['source_file_code']}")
        print(f"Sheet:       {row['sheet_name']}")
        print(f"Excel row:   {row['row_number']}")

if __name__ == "__main__":
    run_tests()
    test_combined_search()
    test_product_details()

