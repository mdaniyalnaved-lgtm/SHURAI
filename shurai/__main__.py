import sys
if __name__=="__main__":
    if "--doctor" in sys.argv:
        from .doctor import main
        raise SystemExit(main())
    from .ui import main
    main()
