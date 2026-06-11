import argparse
import re
import requests
from datetime import datetime, timedelta
from collections import Counter, defaultdict
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

bugzilla_bug_url = "https://bugzilla.suse.com/rest/bug"
bugzilla_link_url = "https://bugzilla.suse.com/show_bug.cgi?id="

def main():
    parser = argparse.ArgumentParser(description='Query Bugzilla REST api.')
    parser.add_argument('-f', '--file', help='  File with bugzilla user emails separated by commas, spaces, or newlines.')
    parser.add_argument('-u', '--user-emails', nargs='+', help='BZ user emails provided directly via command line.')
    parser.add_argument('--from-date', help='Start date (YYYY-MM-DD).')
    parser.add_argument('--to-date', help='End date (YYYY-MM-DD).')
    parser.add_argument('-l', '--list-bugs', action='store_true', help='Print the found bugs')
    parser.add_argument('--api-key', help='Bugzilla api key.')
    parser.add_argument('-g', '--date-granularity', choices=['daily', 'weekly', 'monthly'], default='daily',
                        help='Granularity for the graph (daily, weekly, monthly). Default: daily.')
    parser.add_argument('--save-graph', help='If provided, a graph with the provided name will be created and saved.')
    args = parser.parse_args()

    # User stuff
    bz_user_emails = set()
    if args.file:
        try:
            with open(args.file, 'r') as f:
                my_bz_users = f.read()
                bz_user_list = re.split(r'[,\s]+', my_bz_users)
                bz_user_list = [bz_user.strip() for bz_user in bz_user_list if bz_user.strip()]
                bz_user_emails.update(bz_user_list)
        except FileNotFoundError:
            print(f"ERROR - {args.file} could not be found.")
            return

    if args.user_emails:
        cmd_user_args = [u.strip() for u in args.user_emails]
        bz_user_emails.update(cmd_user_args)

    # Date stuff
    from_date = None
    to_date = None
    date_format = "%Y-%m-%d"

    if args.from_date:
        try:
            from_date = datetime.strptime(args.from_date, date_format)
        except ValueError:
            print(f"ERROR - '{args.from_date}' does not have the correct format (YYYY-MM-DD).")
            return

    if args.to_date:
        try:
            to_date = datetime.strptime(args.to_date, date_format)
        except ValueError:
            print(f"ERROR - '{args.to_date}' does not have the correct format (YYYY-MM-DD).")
            return

    # The script still works without a key but only for public bugs
    # be careful to not get partial results
    if not args.api_key:
        print("WARNING: No bugzilla API key provided - only public bugs will be retrieved.")

    bz_bug_ids = set()
    bug_creation_times = {}
    priority_totals = Counter()
    product_totals = Counter()
    severity_totals = Counter()
    severity_status_totals = defaultdict(int)
    severity_status_resolution_totals = defaultdict(int)
    creation_dates = []
    
    if not bz_user_emails:
        bz_user_emails.add('NO_USERS_SET')

    for bz_bug_author in bz_user_emails:
        my_query_params = {
            'include_fields': 'id,creation_time,priority,product,resolution,severity,status',
        }
        
        if bz_user_emails != {'NO_USERS_SET'}:
            my_query_params['creator'] = bz_bug_author

        if from_date:
            my_query_params['creation_time'] = from_date.strftime('%Y-%m-%d')
        if to_date:
            my_query_params['creation_time_until'] = to_date.strftime('%Y-%m-%d')

        print(my_query_params)
        if args.api_key:
            my_query_params['api_key'] = args.api_key

        # Actual API request
        try:
            api_res = requests.get(bugzilla_bug_url, params=my_query_params)
            api_res.raise_for_status()
        except requests.RequestException as e:
            print(f"ERROR - querying for '{bz_bug_author}' failed. {e}")
            continue

        # Response parsing
        res_data = api_res.json()
        my_bugs = res_data.get('bugs', [])
        for bug in my_bugs:
            bug_id = bug.get('id')
            created_str = bug.get('creation_time')
            priority = bug.get('priority', '---')
            product = bug.get('product', 'Unknown')
            severity = bug.get('severity', '---')
            status = bug.get('status', '---')
            resolution = bug.get('resolution', '---')

            # Parse creation_time_str into datetime object
            creation_time = datetime.strptime(created_str, "%Y-%m-%dT%H:%M:%SZ")
            # Additional date filtering just to be sure
            if from_date and creation_time < from_date:
                continue
            if to_date and creation_time > to_date:
                continue

            bz_bug_ids.add(bug_id)
            bug_creation_times[bug_id] = created_str
            creation_dates.append(creation_time.date())

            # Update the totals
            priority_totals[priority] += 1
            product_totals[product] += 1
            severity_totals[severity] += 1

            # Update the combined totals
            severity_status_key = f"{severity} - {status}"
            severity_status_totals[severity_status_key] += 1

            severity_status_resolution_key = f"{severity} - {status} - {resolution}"
            severity_status_resolution_totals[severity_status_resolution_key] += 1

    # RESULTS
    print(f"Total unique bugs: {len(bz_bug_ids)}\n")

    # Print number of bugs per priority, sorted from greatest to smallest
    print("Number of bugs per priority (sorted from greatest to smallest):")
    for priority, count in priority_totals.most_common():
        print(f"  {priority}: {count}")
    print()

    # Print number of bugs per product, sorted from greatest to smallest
    print("Number of bugs per product (sorted from greatest to smallest):")
    for product, count in product_totals.most_common():
        print(f"  {product}: {count}")
    print()

    # Print number of bugs per severity, sorted from greatest to smallest
    print("Number of bugs per severity (sorted from greatest to smallest):")
    for severity, count in severity_totals.most_common():
        print(f"  {severity}: {count}")
    print()

    # Print number of bugs per severity-status combination
    print("Number of bugs per severity and status (sorted from greatest to smallest):")
    sorted_severity_status = sorted(severity_status_totals.items(), key=lambda x: x[1], reverse=True)
    for key, count in sorted_severity_status:
        print(f"  {key}: {count}")
    print()

    # Print number of bugs per severity-status-resolution combination
    print("Number of bugs per severity, status, and resolution (sorted from greatest to smallest):")
    sorted_severity_status_resolution = sorted(severity_status_resolution_totals.items(), key=lambda x: x[1], reverse=True)
    for key, count in sorted_severity_status_resolution:
        print(f"  {key}: {count}")
    print()

    if args.list_bugs:
        print ("List of Bugs:")
        for bugid in bz_bug_ids:
            print(bugzilla_link_url + str(bugid))
        print()


    # GRAPH STUFF
    if args.save_graph:
        if creation_dates:
            # Group based on selected granularity
            date_counts = Counter()
            if args.date_granularity == 'daily':
                date_counts = Counter(creation_dates)
            elif args.date_granularity == 'weekly':
                # Convert all dates to the Monday of the week
                week_dates = [date - timedelta(days=date.weekday()) for date in creation_dates]
                date_counts = Counter(week_dates)
            elif args.date_granularity == 'monthly':
                # Convert all dates to the first day of the month
                month_dates = [date.replace(day=1) for date in creation_dates]
                date_counts = Counter(month_dates)

            sorted_dates = sorted(date_counts.items())
            dates, counts = zip(*sorted_dates)

            plt.figure(figsize=(10, 6))

            plt.bar(dates, counts, width=4)

            plt.title('Number of Bugs Created Over Time')
            plt.xlabel('Date')
            plt.ylabel('Number of Bugs')

            # Format x axis based on granularity
            if args.date_granularity == 'daily':
                plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
                plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
            elif args.date_granularity == 'weekly':
                plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
                plt.gca().xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
            elif args.date_granularity == 'monthly':
                plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))

            plt.gcf().autofmt_xdate()
            plt.tight_layout()

            plt.savefig(args.save_graph)
            print(f"Graph saved to {args.save_graph}")
        else:
            print("No bugs found to generate the time series graph.")


if __name__ == '__main__':
    main()
